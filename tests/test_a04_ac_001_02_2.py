from pathlib import Path
import re


ROOT = Path(__file__).resolve().parent.parent
STATUS_PAGE = ROOT / "frontend" / "src" / "pages" / "ReservationStatusPage.jsx"
APP_FILE = ROOT / "frontend" / "src" / "App.jsx"


def test_AC_001_02_status_page_displays_no_reservations_message():
    status_src = STATUS_PAGE.read_text(encoding="utf-8")
    app_src = APP_FILE.read_text(encoding="utf-8")

    # App에서 선택된 날짜와 날짜 변경 핸들러를 예약 현황 화면에 전달한다.
    assert "<ReservationStatusPage" in app_src
    assert "date={date}" in app_src
    assert "onDateChange={setDate}" in app_src

    # 날짜 입력 변경 시 onDateChange를 호출하고, 날짜가 바뀌면 예약 목록을 다시 조회한다.
    date_input_match = re.search(
        r'<input\b(?:[^>]|=>)*?type="date"(?:[^>]|=>)*?value=\{date\}(?:[^>]|=>)*?onChange=\{\(e\) => onDateChange\(e\.target\.value\)\}(?:[^>]|=>)*?/>',
        status_src,
        re.DOTALL,
    )
    assert date_input_match is not None
    assert "api.fetchReservations(date)" in status_src
    assert "setData(result)" in status_src
    assert "[date, reloadKey]" in status_src

    # 날짜가 선택된 상태에서 모든 회의실의 예약 건수가 0건일 때만 "예약이 없습니다"를 표시한다.
    assert "const noDate = !date;" in status_src
    assert "const isEmpty = !noDate && data !== null && rooms.every((r) => r.count === 0);" in status_src
    assert '{isEmpty && <div className="empty-box">예약이 없습니다</div>}' in status_src
    assert "{!noDate && data && !isEmpty && (" in status_src
    assert status_src.index("예약이 없습니다") < status_src.index('<div className="room-grid">')
