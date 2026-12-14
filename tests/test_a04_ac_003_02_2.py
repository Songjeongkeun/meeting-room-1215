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


def _ensure_frontend_built() -> Path:
    repo_root = Path(__file__).resolve().parent.parent
    static_dir = repo_root / "frontend" / "dist"
    if not (static_dir / "index.html").is_file():
        subprocess.run(["npm", "run", "build"], cwd=repo_root / "frontend", check=True)
    return static_dir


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
    raise RuntimeError("서버가 제한 시간 내에 시작되지 않았습니다.")


def test_AC_003_02_cancel_with_wrong_password_keeps_item_on_status_page(tmp_path):
    static_dir = _ensure_frontend_built()
    db_path = tmp_path / "test.db"
    port = _find_free_port()
    base_url = f"http://127.0.0.1:{port}"

    app = create_app(db_path=str(db_path), static_dir=str(static_dir))
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    server.install_signal_handlers = lambda: None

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
                page.goto(base_url, wait_until="networkidle")

                page.get_by_label("날짜").fill("2026-12-14")

                room_a = page.locator('section[aria-label="A회의실"]')
                expect(room_a.get_by_text("김민지")).to_be_visible()
                expect(room_a.get_by_text("09:00 – 10:00")).to_be_visible()
                expect(room_a.get_by_text("1건")).to_be_visible()

                pw_input = room_a.get_by_label("취소 비밀번호 (숫자 4자리) 김민지 09:00")
                pw_input.fill("0000")
                room_a.get_by_role("button", name="취소").click()

                expect(room_a.get_by_role("alert")).to_have_text("비밀번호가 맞지 않습니다")
                expect(room_a.get_by_text("김민지")).to_be_visible()
                expect(room_a.get_by_text("09:00 – 10:00")).to_be_visible()
                expect(room_a.get_by_text("1건")).to_be_visible()
                expect(pw_input).to_have_value("")

                page.reload(wait_until="networkidle")
                page.get_by_label("날짜").fill("2026-12-14")
                expect(room_a.get_by_text("김민지")).to_be_visible()
                expect(room_a.get_by_text("09:00 – 10:00")).to_be_visible()
            finally:
                browser.close()
    finally:
        server.should_exit = True
        thread.join(timeout=5.0)
