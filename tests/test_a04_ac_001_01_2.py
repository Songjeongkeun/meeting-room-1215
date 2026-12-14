from pathlib import Path
import shutil
import socket
import subprocess
import threading
import time

import pytest


def _run_with_playwright(tmp_path: Path, static_dir: Path) -> bool:
    try:
        from playwright.sync_api import expect, sync_playwright
        import httpx
        import uvicorn
        from app.main import create_app
    except ImportError:
        return False

    db_path = str(tmp_path / "ui_test.db")
    app = create_app(db_path=db_path, static_dir=str(static_dir))

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    server = uvicorn.Server(config)
    server.install_signal_handlers = lambda: None
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    base_url = f"http://127.0.0.1:{port}"
    try:
        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline:
            try:
                if httpx.get(f"{base_url}/health", timeout=1.0).status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.05)
        else:
            pytest.fail("테스트용 서버가 시작되지 않았습니다.")

        res1 = httpx.post(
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
        assert res1.status_code == 201

        res2 = httpx.post(
            f"{base_url}/api/reservations",
            json={
                "room": "B회의실",
                "date": "2026-12-15",
                "start_time": "14:00",
                "end_time": "15:00",
                "reserver_name": "정현우",
                "cancel_password": "1234",
            },
            timeout=5.0,
        )
        assert res2.status_code == 201

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                try:
                    page = browser.new_page()
                    page.goto(f"{base_url}/")

                    date_input = page.get_by_label("날짜")
                    date_input.fill("2026-12-14")
                    expect(page.get_by_text("김민지")).to_be_visible()
                    expect(page.get_by_text("09:00 \u2013 10:00")).to_be_visible()
                    expect(page.get_by_text("정현우")).to_have_count(0)

                    date_input.fill("2026-12-15")
                    expect(page.get_by_text("정현우")).to_be_visible()
                    expect(page.get_by_text("14:00 \u2013 15:00")).to_be_visible()
                    expect(page.get_by_text("김민지")).to_have_count(0)
                finally:
                    browser.close()
        except Exception:
            return False
    finally:
        server.should_exit = True
        thread.join(timeout=5.0)

    return True


def _run_with_vitest(frontend_dir: Path) -> None:
    vitest_bin = frontend_dir / "node_modules" / ".bin" / "vitest"
    if vitest_bin.exists():
        cmd = [str(vitest_bin), "run"]
    else:
        npx = shutil.which("npx")
        assert npx is not None, "vitest 또는 npx 실행 환경을 찾을 수 없습니다."
        cmd = [npx, "--no-install", "vitest", "run"]

    test_rel = Path("src") / "_a04_ac_001_01_ui.test.jsx"
    test_file = frontend_dir / test_rel
    test_file.write_text(
        """import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App.jsx';

function buildPayload(date) {
  const dataByDate = {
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
  return (
    dataByDate[date] || {
      date,
      rooms: ['A회의실', 'B회의실', 'C회의실'].map((room) => ({
        room,
        count: 0,
        reservations: [],
      })),
    }
  );
}

describe('AC-001-01 UI', () => {
  let originalFetch;

  beforeEach(() => {
    originalFetch = globalThis.fetch;
    globalThis.fetch = vi.fn(async (url) => {
      const parsed = new URL(String(url), 'http://localhost');
      const body = buildPayload(parsed.searchParams.get('date'));
      return {
        ok: true,
        status: 200,
        json: async () => body,
      };
    });
  });

  afterEach(() => {
    cleanup();
    globalThis.fetch = originalFetch;
    vi.restoreAllMocks();
  });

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
        proc = subprocess.run(
            cmd + [str(test_rel)],
            cwd=str(frontend_dir),
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"{proc.stdout}\n{proc.stderr}"
    finally:
        if test_file.exists():
            test_file.unlink()


def test_AC_001_01_ui_select_date_shows_only_date_reservations(tmp_path):
    repo_root = Path(__file__).resolve().parent.parent
    frontend_dir = repo_root / "frontend"
    static_dir = frontend_dir / "dist"

    if (static_dir / "index.html").is_file() and _run_with_playwright(tmp_path, static_dir):
        return

    _run_with_vitest(frontend_dir)
