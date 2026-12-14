from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUS_PAGE = ROOT / "frontend" / "src" / "pages" / "ReservationStatusPage.jsx"
API_JS = ROOT / "frontend" / "src" / "api.js"


def test_AC_003_01_status_page_cancel_success_updates_list():
    status_src = STATUS_PAGE.read_text(encoding="utf-8")
    api_src = API_JS.read_text(encoding="utf-8")

    # 각 예약 항목에 비밀번호 입력과 취소 버튼이 있고 handleCancel을 호출한다
    assert "cancel-pw-${item.id}" in status_src
    assert "onClick={() => handleCancel(item.id)}" in status_src
    assert "취소" in status_src

    # api.js에 취소 API 호출이 정의되어 있다
    assert "export function cancelReservation(id, cancelPassword)" in api_src
    assert "/api/reservations/${id}/cancel" in api_src
    assert "cancel_password: cancelPassword" in api_src

    # 취소 성공 시 목록을 다시 불러와(reloadKey 갱신) 화면 목록을 갱신한다
    assert "async function handleCancel(id)" in status_src
    cancel_call = "await api.cancelReservation(id, password)"
    assert cancel_call in status_src
    try_start = status_src.index(cancel_call)
    catch_start = status_src.index("catch (err)", try_start)
    success_block = status_src[try_start:catch_start]
    assert "setReloadKey((k) => k + 1)" in success_block

    # reloadKey가 바뀌면 예약 목록을 다시 조회해 data 상태를 갱신한다
    assert "api.fetchReservations(date)" in status_src
    assert "setData(result)" in status_src
    assert "[date, reloadKey]" in status_src
    assert "{room.reservations.map((item) =>" in status_src
    assert "예약이 없습니다" in status_src
