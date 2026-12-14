from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUS_SRC = ROOT / "frontend" / "src" / "pages" / "ReservationStatusPage.jsx"
API_SRC = ROOT / "frontend" / "src" / "api.js"


def test_AC_003_02_status_page_shows_error_and_keeps_list_on_wrong_password():
    status_text = STATUS_SRC.read_text(encoding="utf-8")
    api_text = API_SRC.read_text(encoding="utf-8")

    assert "const WRONG_PASSWORD = '비밀번호가 맞지 않습니다';" in status_text

    fn_start = status_text.index("async function handleCancel(id)")
    fn_end = status_text.index("\n  return (", fn_start)
    handle_cancel = status_text[fn_start:fn_end]

    try_idx = handle_cancel.index("try {")
    catch_idx = handle_cancel.index("} catch (err) {")
    finally_idx = handle_cancel.index("} finally {")
    try_block = handle_cancel[try_idx:catch_idx]
    catch_block = handle_cancel[catch_idx:finally_idx]

    assert "await api.cancelReservation(id, password);" in try_block
    assert "setReloadKey((k) => k + 1);" in try_block

    assert "err.status === 403" in catch_block
    assert "setError(id, WRONG_PASSWORD);" in catch_block
    assert "setPasswords((prev) => ({ ...prev, [id]: '' }));" in catch_block
    assert "setData" not in handle_cancel
    assert "setReloadKey" not in catch_block

    assert "onClick={() => handleCancel(item.id)}" in status_text
    assert "{errors[item.id] && (" in status_text
    assert 'role="alert"' in status_text

    assert "`/api/reservations/${id}/cancel`" in api_text
    assert "if (!res.ok) {" in api_text
    assert "throw new ApiError(res.status" in api_text
