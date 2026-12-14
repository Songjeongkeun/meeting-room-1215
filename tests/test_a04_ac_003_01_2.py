from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
STATUS_PAGE = ROOT / "frontend" / "src" / "pages" / "ReservationStatusPage.jsx"
API_JS = ROOT / "frontend" / "src" / "api.js"


def test_AC_003_01_status_page_cancels_reservation_and_refreshes():
    status_src = STATUS_PAGE.read_text(encoding="utf-8")
    api_src = API_JS.read_text(encoding="utf-8")

    assert "export function cancelReservation(id, cancelPassword)" in api_src
    assert "`/api/reservations/${id}/cancel`" in api_src
    assert "cancel_password: cancelPassword" in api_src
    assert "export function fetchReservations(date)" in api_src

    assert re.search(r"id=\{`cancel-pw-\$\{item\.id\}`\}", status_src)
    assert "onClick={() => handleCancel(item.id)}" in status_src
    assert "취소" in status_src

    try_block = status_src[status_src.index("try {"):status_src.index("} catch (err)")]
    assert "await api.cancelReservation(id, password)" in try_block
    assert "setPasswords((prev) => ({ ...prev, [id]: '' }))" in try_block
    assert "setReloadKey((k) => k + 1)" in try_block

    assert "api.fetchReservations(date)" in status_src
    assert "setData(result)" in status_src
    assert "[date, reloadKey]" in status_src
    assert "room.reservations.map((item) => (" in status_src
    assert "예약이 없습니다" in status_src
