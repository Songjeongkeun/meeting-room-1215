from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUS_PAGE = ROOT / "frontend" / "src" / "pages" / "ReservationStatusPage.jsx"
API_JS = ROOT / "frontend" / "src" / "api.js"


def test_AC_003_02_status_page_cancel_wrong_password_keeps_list():
    status_src = STATUS_PAGE.read_text(encoding="utf-8")
    api_src = API_JS.read_text(encoding="utf-8")

    # API 클라이언트는 403 등 실패 응답 시 status를 포함한 ApiError를 던진다.
    assert "export function cancelReservation(id, cancelPassword)" in api_src
    assert "/api/reservations/${id}/cancel" in api_src
    assert "throw new ApiError(res.status" in api_src

    # 화면에 비밀번호 오류 문구와 항목별 오류 표시 및 목록 렌더링이 존재한다.
    assert "const WRONG_PASSWORD = '비밀번호가 맞지 않습니다'" in status_src
    assert "room.reservations.map((item) =>" in status_src
    assert "onClick={() => handleCancel(item.id)}" in status_src
    assert "{errors[item.id] && (" in status_src

    # handleCancel 내부에서 성공 시에만 목록을 다시 불러오고, 403 오류 시 목록(data)을 지우거나 재조회하지 않는다.
    handle_start = status_src.index("async function handleCancel(id)")
    try_start = status_src.index("try {", handle_start)
    catch_start = status_src.index("catch (err) {", try_start)
    finally_start = status_src.index("finally {", catch_start)

    try_block = status_src[try_start:catch_start]
    catch_block = status_src[catch_start:finally_start]

    assert "api.cancelReservation(id, password)" in try_block
    assert "setReloadKey" in try_block

    assert "err.status === 403" in catch_block
    assert "setError(id, WRONG_PASSWORD)" in catch_block
    assert "setPasswords" in catch_block
    assert "setData" not in catch_block
    assert "setReloadKey" not in catch_block
