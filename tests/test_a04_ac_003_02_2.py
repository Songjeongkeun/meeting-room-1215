import os
import socket
import subprocess
import threading
import time
import uuid
from pathlib import Path
from typing import Optional

import httpx
import pytest
import uvicorn

from app.main import create_app

REPO_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = REPO_ROOT / "frontend"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_for_server(base_url: str, timeout: float = 5.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            res = httpx.get(f"{base_url}/health", timeout=0.5)
            if res.status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.05)
    raise RuntimeError("테스트용 FastAPI 서버가 시작되지 않았습니다.")


def _prepare_static_dir(tmp_path: Path) -> Optional[Path]:
    dist_dir = FRONTEND_DIR / "dist"
    if (dist_dir / "index.html").is_file():
        return dist_dir
    if (FRONTEND_DIR / "node_modules").is_dir():
        out_dir = tmp_path / "dist"
        npx_cmd = "npx.cmd" if os.name == "nt" else "npx"
        build = subprocess.run(
            [npx_cmd, "vite", "build", "--outDir", str(out_dir)],
            cwd=str(FRONTEND_DIR),
            capture_output=True,
            text=True,
            timeout=60,
        )
        if build.returncode == 0 and (out_dir / "index.html").is_file():
            return out_dir
    return None


def _try_playwright_test(tmp_path: Path) -> bool:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False

    static_dir = _prepare_static_dir(tmp_path)
    if static_dir is None:
        return False

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception:
            return False

        port = _free_port()
        app = create_app(db_path=str(tmp_path / "test.db"), static_dir=str(static_dir))
        config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        base_url = f"http://127.0.0.1:{port}"

        try:
            _wait_for_server(base_url)

            create_res = httpx.post(
                f"{base_url}/api/reservations",
                json={
                    "room": "A회의실",
                    "date": "2026-12-14",
                    "start_time": "10:00",
                    "end_time": "11:00",
                    "reserver_name": "김민지",
                    "cancel_password": "1234",
                },
                timeout=5.0,
            )
            assert create_res.status_code == 201

            page = browser.new_page()
            page.goto(base_url, wait_until="networkidle")
            page.get_by_label("날짜").fill("2026-12-14")
            page.get_by_text("김민지").wait_for(state="visible", timeout=5000)
            assert page.get_by_text("10:00 – 11:00").is_visible()
            assert page.get_by_text("1건").is_visible()

            pw_input = page.get_by_label("취소 비밀번호 (숫자 4자리) 김민지 10:00")
            pw_input.fill("0000")
            page.get_by_role("button", name="취소").click()

            page.get_by_text("비밀번호가 맞지 않습니다").wait_for(state="visible", timeout=5000)
            assert page.get_by_text("김민지").is_visible()
            assert page.get_by_text("10:00 – 11:00").is_visible()
            assert page.get_by_text("1건").is_visible()
            assert pw_input.input_value() == ""

            page.reload(wait_until="networkidle")
            page.get_by_label("날짜").fill("2026-12-14")
            page.get_by_text("김민지").wait_for(state="visible", timeout=5000)

            list_res = httpx.get(
                f"{base_url}/api/reservations",
                params={"date": "2026-12-14"},
                timeout=5.0,
            )
            assert list_res.status_code == 200
            room_a = next(r for r in list_res.json()["rooms"] if r["room"] == "A회의실")
            assert room_a["count"] == 1
            assert room_a["reservations"][0]["reserver_name"] == "김민지"
        finally:
            browser.close()
            server.should_exit = True
            thread.join(timeout=5)

    return True


def _run_vitest_test() -> None:
    if not (FRONTEND_DIR / "node_modules").is_dir():
        pytest.fail("화면 테스트 실행 환경(Playwright 또는 frontend/node_modules)이 필요합니다.")

    temp_name = f"_tmp_ac_003_02_{uuid.uuid4().hex}.test.jsx"
    temp_file = FRONTEND_DIR / "src" / temp_name
    temp_file.write_text(
        """import { render, screen, fireEvent } from '@testing-library/react';
import { vi, describe, it, expect } from 'vitest';
import * as api from './api.js';
import ReservationStatusPage from './ReservationStatusPage.jsx';

vi.mock('./api.js');

describe('AC-003-02', () => {
  it('비밀번호가 틀리면 안내가 나오고 예약이 그대로 남는다', async () => {
    api.fetchReservations.mockResolvedValue({
      date: '2026-12-14',
      rooms: [
        {
          room: 'A회의실',
          count: 1,
          reservations: [
            { id: 1, start_time: '10:00', end_time: '11:00', reserver_name: '김민지' },
          ],
        },
        { room: 'B회의실', count: 0, reservations: [] },
        { room: 'C회의실', count: 0, reservations: [] },
      ],
    });
    api.cancelReservation.mockRejectedValue(
      Object.assign(new Error('비밀번호가 맞지 않습니다'), { status: 403 }),
    );

    render(
      <ReservationStatusPage
        date="2026-12-14"
        onDateChange={() => {}}
        onReserve={() => {}}
      />,
    );

    expect(await screen.findByText('김민지')).toBeTruthy();
    expect(screen.getByText('10:00 – 11:00')).toBeTruthy();
    expect(screen.getByText('1건')).toBeTruthy();

    const input = screen.getByLabelText('취소 비밀번호 (숫자 4자리) 김민지 10:00');
    fireEvent.change(input, { target: { value: '0000' } });
    fireEvent.click(screen.getByRole('button', { name: '취소' }));

    expect(await screen.findByText('비밀번호가 맞지 않습니다')).toBeTruthy();
    expect(api.cancelReservation).toHaveBeenCalledWith(1, '0000');
    expect(screen.getByText('김민지')).toBeTruthy();
    expect(screen.getByText('10:00 – 11:00')).toBeTruthy();
    expect(screen.getByText('1건')).toBeTruthy();
    expect(input.value).toBe('');
  });
});
""",
        encoding="utf-8",
    )
    npx_cmd = "npx.cmd" if os.name == "nt" else "npx"
    try:
        result = subprocess.run(
            [npx_cmd, "vitest", "run", f"src/{temp_name}"],
            cwd=str(FRONTEND_DIR),
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    finally:
        temp_file.unlink(missing_ok=True)


def test_AC_003_02_ui_cancel_with_wrong_password_keeps_reservation(tmp_path):
    if not _try_playwright_test(tmp_path):
        _run_vitest_test()
