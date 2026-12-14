from pathlib import Path
import re


ROOT = Path(__file__).resolve().parent.parent
STATUS_PAGE_PATH = ROOT / "frontend" / "src" / "pages" / "ReservationStatusPage.jsx"
APP_PATH = ROOT / "frontend" / "src" / "App.jsx"
API_PATH = ROOT / "frontend" / "src" / "api.js"


def test_AC_001_02_status_page_shows_empty_message(client):
    status_src = STATUS_PAGE_PATH.read_text(encoding="utf-8")
    app_src = APP_PATH.read_text(encoding="utf-8")
    api_src = API_PATH.read_text(encoding="utf-8")

    # 1. App이 예약 현황 화면에 날짜 상태와 변경 핸들러를 전달한다.
    assert "<ReservationStatusPage" in app_src
    assert "date={date}" in app_src
    assert "onDateChange={setDate}" in app_src

    # 2. 예약 현황 화면이 날짜 입력으로 날짜를 고르면 API를 통해 해당 날짜 예약을 조회한다.
    assert 'type="date"' in status_src
    assert 'aria-label="날짜"' in status_src
    assert "onChange={(e) => onDateChange(e.target.value)}" in status_src
    assert "api.fetchReservations(date)" in status_src
    assert "setData(result)" in status_src
    assert "[date, reloadKey]" in status_src
    assert "/api/reservations?date=" in api_src

    # 3. 예약이 없는 날짜(모든 회의실의 count === 0)일 때 "예약이 없습니다"를 표시하고 회의실 목록은 숨긴다.
    assert re.search(
        r"const\s+isEmpty\s*=\s*!noDate\s*&&\s*data\s*!==\s*null\s*&&\s*rooms\.every\(\(r\)\s*=>\s*r\.count\s*===\s*0\)",
        status_src,
    )
    assert '{isEmpty && <div className="empty-box">예약이 없습니다</div>}' in status_src
    assert "{!noDate && data && !isEmpty && (" in status_src

    # 4. 실제 API에서도 예약이 없는 날짜를 조회하면 모든 회의실의 count가 0으로 반환되어 화면의 isEmpty 조건을 만족한다.
    res = client.get("/api/reservations", params={"date": "2030-05-01"})
    assert res.status_code == 200
    body = res.json()
    assert body["date"] == "2030-05-01"
    assert len(body["rooms"]) == 3
    assert all(room["count"] == 0 and room["reservations"] == [] for room in body["rooms"])
