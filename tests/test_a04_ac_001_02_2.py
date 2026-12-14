from pathlib import Path

STATUS_PAGE = (
    Path(__file__).resolve().parent.parent
    / "frontend"
    / "src"
    / "pages"
    / "ReservationStatusPage.jsx"
)


def test_AC_001_02_status_page_shows_empty_message():
    src = STATUS_PAGE.read_text(encoding="utf-8")

    # 날짜 선택 입력이 존재하고 선택 시 상위 상태를 갱신한다.
    assert 'type="date"' in src
    assert 'aria-label="날짜"' in src
    assert "onChange={(e) => onDateChange(e.target.value)}" in src

    # 날짜가 바뀌면 해당 날짜의 예약을 조회해 data 상태를 갱신한다.
    assert "api.fetchReservations(date)" in src
    assert "setData(result)" in src
    assert "[date, reloadKey]" in src

    # 선택한 날짜가 있고 응답의 모든 회의실 예약 건수가 0이면 빈 상태(isEmpty)로 판단한다.
    assert "const noDate = !date;" in src
    assert "const rooms = data && !noDate ? data.rooms : [];" in src
    assert "const isEmpty = !noDate && data !== null && rooms.every((r) => r.count === 0);" in src

    # 예약이 없는 경우 "예약이 없습니다" 문구를 표시하고 회의실 목록은 그리지 않는다.
    assert '{isEmpty && <div className="empty-box">예약이 없습니다</div>}' in src
    assert "{!noDate && data && !isEmpty && (" in src
