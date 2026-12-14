from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_SRC = ROOT / "frontend" / "src" / "App.jsx"
API_SRC = ROOT / "frontend" / "src" / "api.js"
STATUS_PAGE_SRC = ROOT / "frontend" / "src" / "pages" / "ReservationStatusPage.jsx"


def test_AC_001_01_status_page_queries_selected_date():
    app_text = APP_SRC.read_text(encoding="utf-8")
    api_text = API_SRC.read_text(encoding="utf-8")
    status_text = STATUS_PAGE_SRC.read_text(encoding="utf-8")

    # App에서 선택한 날짜 상태를 ReservationStatusPage로 전달하고 변경 콜백을 연결한다.
    assert "const [date, setDate] = useState(todayString());" in app_text
    assert "<ReservationStatusPage" in app_text
    assert "date={date}" in app_text
    assert "onDateChange={setDate}" in app_text

    # API 클라이언트는 선택한 날짜를 쿼리 파라미터로 조회한다.
    assert "export function fetchReservations(date)" in api_text
    assert "`/api/reservations?date=${encodeURIComponent(date)}`" in api_text

    # 예약 현황 화면은 날짜 입력값 변경 시 onDateChange를 호출한다.
    assert 'type="date"' in status_text
    assert 'aria-label="날짜"' in status_text
    assert "value={date}" in status_text
    assert "onChange={(e) => onDateChange(e.target.value)}" in status_text

    # date가 바뀔 때마다 해당 날짜로 조회하고 이전 날짜의 목록은 비우거나 무시한다.
    assert "if (!date)" in status_text
    assert "setData(null);" in status_text
    assert "let ignore = false;" in status_text
    assert ".fetchReservations(date)" in status_text
    assert "if (ignore) return;" in status_text
    assert "setData(result);" in status_text
    assert "ignore = true;" in status_text
    assert "[date, reloadKey]" in status_text

    # 조회된 해당 날짜의 회의실별 예약 목록(시간, 예약자 이름, 회의 목적)을 렌더링한다.
    assert "const rooms = data && !noDate ? data.rooms : [];" in status_text
    assert "rooms.map((room) => (" in status_text
    assert "room.reservations.map((item) => (" in status_text
    assert "{item.start_time} – {item.end_time}" in status_text
    assert "{item.reserver_name}" in status_text
    assert "{item.purpose && (" in status_text
