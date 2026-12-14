import shutil
import socket
import subprocess
import threading
import time
import uuid
from pathlib import Path

import httpx
import uvicorn

from app.main import create_app

REPO_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = REPO_ROOT / "frontend"


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _resolve_static_dir(tmp_path: Path) -> Path | None:
    default_dist = FRONTEND_DIR / "dist"
    if (default_dist / "index.html").is_file():
        return default_dist

    vite_bin = FRONTEND_DIR / "node_modules" / ".bin" / "vite"
    if vite_bin.exists():
        built_dist = tmp_path / "dist"
        subprocess.run(
            [str(vite_bin), "build", "--outDir", str(built_dist)],
            cwd=FRONTEND_DIR,
            check=True,
            capture_output=True,
            text=True,
        )
        if (built_dist / "index.html").is_file():
            return built_dist
    return None


def _run_with_playwright(tmp_path: Path) -> bool:
    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import expect, sync_playwright
    except ImportError:
        return False

    static_dir = _resolve_static_dir(tmp_path)
    if static_dir is None:
        return False

    db_path = tmp_path / "screen_ac_001_01.db"
    app = create_app(db_path=str(db_path), static_dir=str(static_dir))
    port = _find_free_port()
    base_url = f"http://127.0.0.1:{port}"

    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    server.install_signal_handlers = lambda: None
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    try:
        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline:
            try:
                res = httpx.get(f"{base_url}/health", timeout=0.5)
                if res.status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(0.05)
        else:
            raise RuntimeError("테스트 서버가 시작되지 않았습니다")

        r1 = httpx.post(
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
        assert r1.status_code == 201

        r2 = httpx.post(
            f"{base_url}/api/reservations",
            json={
                "room": "B회의실",
                "date": "2026-12-15",
                "start_time": "14:00",
                "end_time": "15:00",
                "reserver_name": "정현우",
                "cancel_password": "5678",
            },
            timeout=5.0,
        )
        assert r2.status_code == 201

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                try:
                    page = browser.new_page()
                    page.goto(base_url, wait_until="networkidle")

                    date_input = page.get_by_label("날짜")
                    date_input.fill("2026-12-14")

                    expect(page.get_by_text("김민지")).to_be_visible()
                    expect(page.get_by_text("09:00 \u2013 10:00")).to_be_visible()
                    expect(page.get_by_label("A회의실").get_by_text("1건")).to_be_visible()
                    expect(page.get_by_text("정현우")).to_have_count(0)

                    date_input.fill("2026-12-15")

                    expect(page.get_by_text("정현우")).to_be_visible()
                    expect(page.get_by_text("14:00 \u2013 15:00")).to_be_visible()
                    expect(page.get_by_label("B회의실").get_by_text("1건")).to_be_visible()
                    expect(page.get_by_text("김민지")).to_have_count(0)
                finally:
                    browser.close()
        except PlaywrightError:
            return False

        return True
    finally:
        server.should_exit = True
        thread.join(timeout=5.0)


def _run_with_vitest() -> None:
    vitest_bin = FRONTEND_DIR / "node_modules" / ".bin" / "vitest"
    if vitest_bin.exists():
        cmd_prefix = [str(vitest_bin)]
    else:
        npx = shutil.which("npx")
        assert npx is not None, "Playwright 브라우저 또는 Vitest 실행 환경이 필요합니다"
        cmd_prefix = [npx, "--no-install", "vitest"]

    tmp_rel = f"src/_tmp_a04_ac_001_01_{uuid.uuid4().hex}.test.jsx"
    tmp_file = FRONTEND_DIR / tmp_rel
    tmp_file.write_text(
        """import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach, afterEach } from 'vitest';
import App from './App.jsx';

const DATA = {
  '2026-12-14': {
    date: '2026-12-14',
    rooms: [
      {
        room: 'A회의실',
        count: 1,
        reservations: [
          { id: 1, start_time: '09:00', end_time: '10:00', reserver_name: '김민지' },
        ],
      },
      { room: 'B회의실', count: 0, reservations: [] },
      { room: 'C회의실', count: 0, reservations: [] },
    ],
  },
  '2026-12-15': {
    date: '2026-12-15',
    rooms: [
      { room: 'A회의실', count: 0, reservations: [] },
      {
        room: 'B회의실',
        count: 1,
        reservations: [
          { id: 2, start_time: '14:00', end_time: '15:00', reserver_name: '정현우' },
        ],
      },
      { room: 'C회의실', count: 0, reservations: [] },
    ],
  },
};

beforeEach(() => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) => {
      const parsed = new URL(url, 'http://localhost');
      const date = parsed.searchParams.get('date');
      const body = DATA[date] || {
        date,
        rooms: ['A회의실', 'B회의실', 'C회의실'].map((room) => ({
          room,
          count: 0,
          reservations: [],
        })),
      };
      return {
        ok: true,
        status: 200,
        json: async () => body,
      };
    }),
  );
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe('AC-001-01', () => {
  it('날짜를 고르면 그 날짜의 예약만 나타난다', async () => {
    render(<App />);
    const dateInput = screen.getByLabelText('날짜');

    fireEvent.change(dateInput, { target: { value: '2026-12-14' } });
    expect(await screen.findByText('김민지')).toBeTruthy();
    expect(screen.getByText('09:00 \\u2013 10:00')).toBeTruthy();
    expect(screen.queryByText('정현우')).toBeNull();

    fireEvent.change(dateInput, { target: { value: '2026-12-15' } });
    expect(await screen.findByText('정현우')).toBeTruthy();
    expect(screen.getByText('14:00 \\u2013 15:00')).toBeTruthy();
    await waitFor(() => expect(screen.queryByText('김민지')).toBeNull());
  });
});
""",
        encoding="utf-8",
    )

    try:
        result = subprocess.run(
            [*cmd_prefix, "run", tmp_rel],
            cwd=FRONTEND_DIR,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    finally:
        tmp_file.unlink(missing_ok=True)


def test_AC_001_01_status_page_shows_only_selected_date_reservations(tmp_path):
    if not _run_with_playwright(tmp_path):
        _run_with_vitest()
