from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUS_PAGE = ROOT / "frontend" / "src" / "pages" / "ReservationStatusPage.jsx"
API_JS = ROOT / "frontend" / "src" / "api.js"
APP_JSX = ROOT / "frontend" / "src" / "App.jsx"


def test_AC_001_01_status_page_fetches_selected_date():
    status_src = STATUS_PAGE.read_text(encoding="utf-8")
    api_src = API_JS.read_text(encoding="utf-8")
    app_src = APP_JSX.read_text(encoding="utf-8")

    # 날짜 선택 입력이 상태와 연결되어 있는지 확인
    assert 'type="date"' in status_src
    assert 'aria-label="날짜"' in status_src
    assert "value={date}" in status_src
    assert "onChange={(e) => onDateChange(e.target.value)}" in status_src
    assert "onDateChange={setDate}" in app_src

    # 날짜가 바뀔 때 선택한 날짜로 예약을 다시 조회해 화면 데이터를 갱신하는지 확인
    assert "if (!date)" in status_src
    assert "setData(null)" in status_src
    assert "api.fetchReservations(date)" in status_src
    assert "setData(result)" in status_src
    assert "[date, reloadKey]" in status_src

    # API 호출이 선택한 date 쿼리 파라미터를 전달하는지 확인
    assert "export function fetchReservations(date)" in api_src
    assert "/api/reservations?date=${encodeURIComponent(date)}" in api_src

    # 조회 결과(회의실별 예약 시간, 예약자 이름, 회의 목적)를 렌더링하는지 확인
    assert "rooms.map" in status_src
    assert "room.reservations.map" in status_src
    assert "item.start_time" in status_src
    assert "item.end_time" in status_src
    assert "item.reserver_name" in status_src
    assert "item.purpose" in status_src
