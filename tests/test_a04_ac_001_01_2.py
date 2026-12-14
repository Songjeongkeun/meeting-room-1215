import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUS_PAGE = ROOT / "frontend" / "src" / "pages" / "ReservationStatusPage.jsx"
APP_FILE = ROOT / "frontend" / "src" / "App.jsx"
API_FILE = ROOT / "frontend" / "src" / "api.js"


def test_AC_001_01_status_page_fetches_selected_date():
    status_src = STATUS_PAGE.read_text(encoding="utf-8")
    app_src = APP_FILE.read_text(encoding="utf-8")
    api_src = API_FILE.read_text(encoding="utf-8")

    # 날짜 선택 입력이 현재 선택된 date를 표시하고 변경 시 onDateChange를 호출한다
    assert 'type="date"' in status_src
    assert "value={date}" in status_src
    assert "onChange={(e) => onDateChange(e.target.value)}" in status_src
    assert "date={date}" in app_src
    assert "onDateChange={setDate}" in app_src

    # 날짜가 바뀌면 해당 날짜로 예약 현황 API를 호출해 상태를 갱신하고 이전 응답은 무시한다
    assert "api.fetchReservations(date)" in status_src
    assert "setData(result)" in status_src
    assert "setData(null)" in status_src
    assert "ignore = true" in status_src
    deps_match = re.search(r"useEffect\([\s\S]*?,\s*\[([^\]]*)\]\s*\)", status_src)
    assert deps_match is not None
    assert "date" in deps_match.group(1)

    # API 클라이언트가 선택한 date 쿼리 파라미터만 전달해 조회한다
    assert "export function fetchReservations(date)" in api_src
    assert "/api/reservations?date=${encodeURIComponent(date)}" in api_src

    # 조회 결과(data.rooms)의 회의실별 예약 시간·예약자 이름·회의 목적을 렌더링한다
    assert "data.rooms" in status_src
    assert "room.reservations.map" in status_src
    assert "item.start_time" in status_src
    assert "item.end_time" in status_src
    assert "item.reserver_name" in status_src
    assert "item.purpose" in status_src
