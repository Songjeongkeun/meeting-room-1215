from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "frontend" / "src" / "pages" / "ReservationStatusPage.jsx"


def source():
    return SRC.read_text(encoding="utf-8")


def test_AC_001_01_date_change_fetches_reservations():
    text = source()
    assert "api.fetchReservations(date)" in text
    assert "[date, reloadKey]" in text  # 날짜가 바뀌면 다시 조회


def test_AC_001_02_empty_message_present():
    assert "예약이 없습니다" in source()


def test_AC_001_03_purpose_shown_below_name_only_when_present():
    text = source()
    name_pos = text.index("item.reserver_name}</span>")
    purpose_pos = text.index("item.purpose")
    assert name_pos < purpose_pos  # 이름 다음 줄에 목적
    assert "{item.purpose && (" in text  # 없으면 그리지 않음


def test_AC_003_cancel_and_wrong_password_message_present():
    text = source()
    assert "api.cancelReservation(id, password)" in text
    assert "비밀번호가 맞지 않습니다" in text
    assert "예약하기" in text
