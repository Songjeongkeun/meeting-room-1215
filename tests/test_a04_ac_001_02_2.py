import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import uuid
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"
DIST_DIR = FRONTEND_DIR / "dist"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _wait_for_server(base_url: str, timeout: float = 10.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"{base_url}/health", timeout=1.0) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.1)
    raise RuntimeError("서버가 제한 시간 내에 시작되지 않았습니다.")


def _ensure_frontend_dist() -> bool:
    if (DIST_DIR / "index.html").is_file():
        return True
    npm_cmd = shutil.which("npm")
    if npm_cmd and (FRONTEND_DIR / "node_modules").is_dir():
        res = subprocess.run(
            [npm_cmd, "run", "build"],
            cwd=str(FRONTEND_DIR),
            capture_output=True,
            text=True,
            timeout=120,
        )
        if res.returncode == 0 and (DIST_DIR / "index.html").is_file():
            return True
    return False


def _verify_with_playwright(browser, tmp_path: Path) -> None:
    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env["DB_PATH"] = str(tmp_path / "ui_test.db")
    env["STATIC_DIR"] = str(DIST_DIR)
    env["PORT"] = str(port)

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=str(ROOT_DIR),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        _wait_for_server(base_url)

        seed_req = urllib.request.Request(
            f"{base_url}/api/reservations",
            data=json.dumps(
                {
                    "room": "A회의실",
                    "date": "2026-12-14",
                    "start_time": "09:00",
                    "end_time": "10:00",
                    "reserver_name": "김민지",
                    "cancel_password": "1234",
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(seed_req, timeout=5.0) as resp:
            assert resp.status == 201

        page = browser.new_page()
        page.goto(base_url, wait_until="networkidle")

        date_input = page.get_by_label("날짜")
        date_input.fill("2026-12-14")
        page.get_by_text("김민지").wait_for(timeout=5000)
        assert page.get_by_text("예약이 없습니다").count() == 0

        date_input.fill("2030-01-01")
        empty_message = page.get_by_text("예약이 없습니다")
        empty_message.wait_for(timeout=5000)
        assert empty_message.is_visible()
        assert page.get_by_text("김민지").count() == 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)


def _verify_with_vitest() -> None:
    vitest_bin = FRONTEND_DIR / "node_modules" / ".bin" / "vitest"
    if vitest_bin.exists():
        cmd = [str(vitest_bin), "run"]
    else:
        npx_cmd = shutil.which("npx")
        assert npx_cmd is not None, "브라우저(Playwright) 또는 Vitest 실행 도구가 필요합니다."
        cmd = [npx_cmd, "--no-install", "vitest", "run"]

    temp_test_file = FRONTEND_DIR / "src" / f"__a04_ac_001_02_2_{uuid.uuid4().hex}.test.jsx"
    temp_test_code = """
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import { vi, describe, it, expect, afterEach } from 'vitest';
import App from './App.jsx';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe('AC-001-02 UI', () => {
  it('예약이 없는 날짜를 고르면 "예약이 없습니다"가 나타난다', async () => {
    vi.stubGlobal('fetch', vi.fn(async (url) => {
      const date = new URL(url, 'http://localhost').searchParams.get('date');
      const rooms = ['A회의실', 'B회의실', 'C회의실'].map((room) => ({
        room,
        count: date === '2026-12-14' && room === 'A회의실' ? 1 : 0,
        reservations:
          date === '2026-12-14' && room === 'A회의실'
            ? [{ id: 1, start_time: '09:00', end_time: '10:00', reserver_name: '김민지' }]
            : [],
      }));
      return {
        ok: true,
        status: 200,
        json: async () => ({ date, rooms }),
      };
    }));

    render(<App />);
    const dateInput = screen.getByLabelText('날짜');
    fireEvent.change(dateInput, { target: { value: '2026-12-14' } });
    expect(await screen.findByText('김민지')).toBeTruthy();
    expect(screen.queryByText('예약이 없습니다')).toBeNull();

    fireEvent.change(dateInput, { target: { value: '2030-01-01' } });
    expect(await screen.findByText('예약이 없습니다')).toBeTruthy();
    await waitFor(() => expect(screen.queryByText('김민지')).toBeNull());
  });
});
""".lstrip()

    temp_test_file.write_text(temp_test_code, encoding="utf-8")
    try:
        rel_test_path = str(temp_test_file.relative_to(FRONTEND_DIR))
        result = subprocess.run(
            [*cmd, rel_test_path],
            cwd=str(FRONTEND_DIR),
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert result.returncode == 0, (
            f"화면 테스트 실패 (code={result.returncode}):\n{result.stdout}\n{result.stderr}"
        )
    finally:
        if temp_test_file.exists():
            temp_test_file.unlink()


def test_AC_001_02_status_page_shows_empty_message(tmp_path):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sync_playwright = None

    if sync_playwright is not None and _ensure_frontend_dist():
        with sync_playwright() as p:
            browser = None
            try:
                browser = p.chromium.launch(headless=True)
            except Exception:
                browser = None
            if browser is not None:
                try:
                    _verify_with_playwright(browser, tmp_path)
                    return
                finally:
                    browser.close()

    _verify_with_vitest()
