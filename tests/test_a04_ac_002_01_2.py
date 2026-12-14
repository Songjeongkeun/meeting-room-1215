import socket
import subprocess
import threading
import time
from pathlib import Path

import httpx
import uvicorn
from playwright.sync_api import expect, sync_playwright

from app.main import create_app


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _wait_for_server(base_url: str, timeout: float = 10.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            res = httpx.get(f"{base_url}/health", timeout=1.0)
            if res.status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.1)
    raise RuntimeError("테스트 서버가 제한 시간 내에 시작되지 않았습니다.")


def test_AC_002_01_submit_reservation_form_updates_status_page(tmp_path):
    root_dir = Path(__file__).resolve().parent.parent
    frontend_dir = root_dir / "frontend"
    dist_dir = frontend_dir / "dist"
    if not (dist_dir / "index.html").is_file():
        subprocess.run(["npm", "run", "build"], cwd=frontend_dir, check=True)

    port = _find_free_port()
    base_url = f"http://127.0.0.1:{port}"
    app = create_app(db_path=str(tmp_path / "test.db"), static_dir=str(dist_dir))
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    server.install_signal_handlers = lambda: None

    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    try:
        _wait_for_server(base_url)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                page = browser.new_page()
                page.goto(base_url)

                expect(page.get_by_role("heading", name="예약 현황")).to_be_visible()
                page.get_by_label("날짜").fill("2026-12-14")
                expect(page.get_by_text("예약이 없습니다")).to_be_visible()

                page.get_by_role("button", name="예약하기").click()
                expect(page.get_by_role("heading", name="예약 입력")).to_be_visible()

                page.get_by_label("회의실").select_option("A회의실")
                page.get_by_label("날짜").fill("2026-12-14")
                page.get_by_label("시작 시간").select_option("10:00")
                page.get_by_label("끝 시간").select_option("11:00")
                page.get_by_label("예약자 이름").fill("홍길동")
                page.get_by_label("취소 비밀번호").fill("1234")
                page.get_by_role("button", name="예약", exact=True).click()

                expect(page.get_by_role("heading", name="예약 현황")).to_be_visible()
                expect(page.get_by_label("날짜")).to_have_value("2026-12-14")
                expect(page.get_by_text("예약이 없습니다")).not_to_be_visible()

                room_a = page.get_by_role("region", name="A회의실")
                expect(room_a).to_be_visible()
                expect(room_a.get_by_text("1건")).to_be_visible()
                expect(room_a.get_by_text("10:00 – 11:00")).to_be_visible()
                expect(room_a.get_by_text("홍길동")).to_be_visible()
            finally:
                browser.close()
    finally:
        server.should_exit = True
        thread.join(timeout=5)
