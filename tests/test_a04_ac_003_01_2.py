import socket
import threading
import time

import httpx
import uvicorn
from playwright.sync_api import expect, sync_playwright

from app.main import create_app


def _find_free_port() -> int:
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
    raise RuntimeError("서버가 제시간에 시작되지 않았습니다")


def test_AC_003_01_cancel_with_correct_password_removes_from_status_page(tmp_path):
    app = create_app(db_path=str(tmp_path / "test.db"))
    port = _find_free_port()
    base_url = f"http://127.0.0.1:{port}"

    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    try:
        _wait_for_server(base_url)

        create_res = httpx.post(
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
        assert create_res.status_code == 201

        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                page = browser.new_page()
                page.goto(base_url)

                expect(page.get_by_role("heading", name="예약 현황")).to_be_visible()
                page.get_by_label("날짜").fill("2026-12-14")

                expect(page.get_by_text("김민지")).to_be_visible()
                expect(page.get_by_text("09:00 – 10:00")).to_be_visible()
                expect(
                    page.get_by_role("region", name="A회의실").get_by_text("1건")
                ).to_be_visible()

                page.get_by_label("취소 비밀번호 (숫자 4자리) 김민지 09:00").fill("1234")
                page.get_by_role("button", name="취소").click()

                expect(page.get_by_text("예약이 없습니다")).to_be_visible()
                expect(page.get_by_text("김민지")).to_have_count(0)
                expect(page.get_by_text("09:00 – 10:00")).to_have_count(0)
            finally:
                browser.close()
    finally:
        server.should_exit = True
        thread.join(timeout=5)
