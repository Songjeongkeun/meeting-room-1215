import os
import socket
import subprocess
import threading
import time
import uuid
from pathlib import Path

import httpx
import uvicorn

from app.main import create_app


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_for_health(base_url: str, timeout: float = 5.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            res = httpx.get(f"{base_url}/health", timeout=0.5)
            if res.status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.05)
    raise RuntimeError("테스트 서버가 제한 시간 내에 시작되지 않았습니다")


def _try_launch_chromium(dist_dir: Path):
    if not (dist_dir / "index.html").is_file():
        return None, None
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None, None
    pw = sync_playwright().start()
    try:
        browser = pw.chromium.launch()
    except Exception:
        pw.stop()
        return None, None
    return pw, browser


def test_AC_001_02_ui_empty_date_shows_no_reservations_message(tmp_path):
    repo_root = Path(__file__).resolve().parent.parent
    frontend_dir = repo_root / "frontend"
    dist_dir = frontend_dir / "dist"

    pw, browser = _try_launch_chromium(dist_dir)
    if pw is not None and browser is not None:
        port = _find_free_port()
        base_url = f"http://127.0.0.1:{port}"
        app = create_app(db_path=str(tmp_path / "ui_test.db"), static_dir=str(dist_dir))
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        try:
            _wait_for_health(base_url)
            seed = httpx.post(
                f"{base_url}/api/reservations",
                json={
                    "room": "A회의실",
                    "date": "2026-12-14",
                    "start_time": "09:00",
                    "end_time": "10:00",
                    "reserver_name": "김민지",
                    "cancel_password": "1234",
                },
                timeout=5.0,
            )
            assert seed.status_code == 201

            page = browser.new_page()
            page.goto(base_url, wait_until="networkidle")
            date_input = page.get_by_label("날짜")

            date_input.fill("2026-12-14")
            page.get_by_text("김민지").wait_for(timeout=5000)
            assert not page.get_by_text("예약이 없습니다").is_visible()

            date_input.fill("2030-01-01")
            empty_notice = page.get_by_text("예약이 없습니다")
            empty_notice.wait_for(timeout=5000)
            assert empty_notice.is_visible()
            assert page.get_by_text("김민지").count() == 0
        finally:
            browser.close()
            pw.stop()
            server.should_exit = True
            thread.join(timeout=5)
        return

    vitest_bin = frontend_dir / "node_modules" / ".bin" / (
        "vitest.cmd" if os.name == "nt" else "vitest"
    )
    assert vitest_bin.is_file(), (
        "화면 테스트를 실행할 Playwright 또는 frontend Vitest가 준비되지 않았습니다."
    )

    temp_test = frontend_dir / "src" / f"_tmp_ac_001_02_{uuid.uuid4().hex}.test.jsx"
    temp_test.write_text(
        """import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi, describe, it, expect, afterEach } from 'vitest';
import App from './App.jsx';

function daily(date, items = {}) {
  return {
    date,
    rooms: ['A회의실', 'B회의실', 'C회의실'].map((room) => ({
      room,
      count: (items[room] || []).length,
      reservations: items[room] || [],
    })),
  };
}

describe('AC-001-02 UI', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('예약이 없는 날짜를 고르면 "예약이 없습니다"라고 나타난다', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (url) => {
      const parsed = new URL(url, 'http://localhost');
      const d = parsed.searchParams.get('date');
      const body =
        d === '2030-01-01'
          ? daily(d)
          : daily(d, {
              A회의실: [
                { id: 1, start_time: '09:00', end_time: '10:00', reserver_name: '김민지' },
              ],
            });
      return new Response(JSON.stringify(body), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      });
    });

    render(<App />);
    expect(await screen.findByText('김민지')).toBeTruthy();
    expect(screen.queryByText('예약이 없습니다')).toBeNull();

    fireEvent.change(screen.getByLabelText('날짜'), { target: { value: '2030-01-01' } });

    expect(await screen.findByText('예약이 없습니다')).toBeTruthy();
    await waitFor(() => expect(screen.queryByText('김민지')).toBeNull());
  });
});
""",
        encoding="utf-8",
    )
    try:
        result = subprocess.run(
            [str(vitest_bin), "run", f"src/{temp_test.name}"],
            cwd=str(frontend_dir),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        assert result.returncode == 0, f"Vitest 실패:\n{result.stdout}\n{result.stderr}"
    finally:
        temp_test.unlink(missing_ok=True)
