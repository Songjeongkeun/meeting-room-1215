import datetime as dt
import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path

import httpx
import pytest
import uvicorn

from app.main import create_app


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_AC_003_01_ui_cancel_with_valid_password_removes_from_status(tmp_path):
    root_dir = Path(__file__).resolve().parent.parent
    frontend_dir = root_dir / "frontend"
    dist_dir = frontend_dir / "dist"

    playwright_available = False
    try:
        from playwright.sync_api import expect, sync_playwright
        playwright_available = True
    except ImportError:
        pass

    if playwright_available and (dist_dir / "index.html").is_file():
        port = _find_free_port()
        app = create_app(db_path=str(tmp_path / "ui_test.db"), static_dir=str(dist_dir))
        server = uvicorn.Server(
            uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
        )
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        base_url = f"http://127.0.0.1:{port}"
        try:
            deadline = time.time() + 10.0
            while time.time() < deadline:
                try:
                    if httpx.get(f"{base_url}/health", timeout=1.0).status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.1)
            else:
                raise AssertionError("서버가 제시간에 시작되지 않았습니다")

            today = dt.date.today().isoformat()
            create_res = httpx.post(
                f"{base_url}/api/reservations",
                json={
                    "room": "A회의실",
                    "date": today,
                    "start_time": "09:00",
                    "end_time": "10:00",
                    "reserver_name": "김민지",
                    "cancel_password": "1234",
                },
                timeout=5.0,
            )
            assert create_res.status_code == 201

            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                try:
                    page = browser.new_page()
                    page.goto(base_url, wait_until="networkidle")
                    expect(page.get_by_text("김민지")).to_be_visible()
                    expect(page.get_by_text("09:00 – 10:00")).to_be_visible()

                    page.get_by_label("취소 비밀번호 (숫자 4자리) 김민지 09:00").fill("1234")
                    page.get_by_role("button", name="취소").click()

                    expect(page.get_by_text("예약이 없습니다")).to_be_visible()
                    expect(page.get_by_text("김민지")).to_have_count(0)
                finally:
                    browser.close()

            list_res = httpx.get(
                f"{base_url}/api/reservations", params={"date": today}, timeout=5.0
            )
            assert list_res.status_code == 200
            rooms = list_res.json()["rooms"]
            assert all(r["count"] == 0 and r["reservations"] == [] for r in rooms)
        finally:
            server.should_exit = True
            thread.join(timeout=5)
        return

    npx_bin = shutil.which("npx")
    if npx_bin and (frontend_dir / "node_modules").is_dir():
        proc = subprocess.run(
            [
                npx_bin,
                "vitest",
                "run",
                "src/ReservationStatusPage.test.jsx",
                "-t",
                "AC-003-01",
            ],
            cwd=str(frontend_dir),
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert proc.returncode == 0, f"화면 테스트 실패:\n{proc.stdout}\n{proc.stderr}"
        assert "AC-003-01" in proc.stdout
        return

    pytest.skip("화면 테스트 실행 환경(Playwright+빌드 산출물 또는 Node+Vitest)이 준비되지 않았습니다")
