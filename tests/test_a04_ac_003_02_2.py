from pathlib import Path

STATUS_PAGE = (
    Path(__file__).resolve().parent.parent
    / "frontend"
    / "src"
    / "pages"
    / "ReservationStatusPage.jsx"
)
API_CLIENT = Path(__file__).resolve().parent.parent / "frontend" / "src" / "api.js"


def test_AC_003_02_status_page_keeps_item_on_wrong_password():
    text = STATUS_PAGE.read_text(encoding="utf-8")
    api_text = API_CLIENT.read_text(encoding="utf-8")

    # API 클라이언트는 403 등 실패 응답 시 status를 포함한 ApiError를 던진다
    assert "throw new ApiError(res.status," in api_text
    assert "cancelReservation(id, cancelPassword)" in api_text

    # 비밀번호 불일치 문구 정의 확인
    assert "const WRONG_PASSWORD = '비밀번호가 맞지 않습니다';" in text

    # handleCancel 내부에서 403 오류 시 목록(data)을 지우거나 재조회하지 않고 오류만 표시한다
    handle_start = text.index("async function handleCancel(id)")
    handle_end = text.index("return (", handle_start)
    handle_cancel = text[handle_start:handle_end]

    try_start = handle_cancel.index("try {")
    catch_start = handle_cancel.index("} catch (err) {")
    finally_start = handle_cancel.index("} finally {")

    try_block = handle_cancel[try_start:catch_start]
    catch_block = handle_cancel[catch_start:finally_start]
    finally_block = handle_cancel[finally_start:]

    # 성공한 경우에만 재조회(reloadKey 증가)가 일어나야 한다
    assert try_block.index("await api.cancelReservation(id, password)") < try_block.index(
        "setReloadKey"
    )

    # 403 오류 시 비밀번호 오류 메시지를 세팅하고 비밀번호 입력만 초기화하며 목록 상태는 유지한다
    assert "err.status === 403" in catch_block
    assert "setError(id, WRONG_PASSWORD)" in catch_block
    assert "setPasswords" in catch_block
    assert "setData" not in handle_cancel
    assert "setReloadKey" not in catch_block
    assert "setReloadKey" not in finally_block

    # 화면에서 예약 목록 항목과 항목별 오류 메시지를 렌더링한다
    assert "room.reservations.map((item) => (" in text
    assert "{errors[item.id] && (" in text
    assert 'role="alert"' in text
