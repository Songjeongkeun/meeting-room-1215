import sqlite3

import pytest

from app.service import (
    AlreadyCancelledError, NotFoundError, OverlapError, ReservationService,
    WrongPasswordError,
)


@pytest.fixture
def svc(db_path):
    s = ReservationService(db_path)
    s.init()
    return s


def book(svc, room="A회의실", date="2026-12-14", start="10:00", end="11:00",
         name="홍길동", pw="1234"):
    return svc.create(room, date, start, end, name, pw)


def room_items(result, room):
    return next(r for r in result["rooms"] if r["room"] == room)["reservations"]


def test_AC_001_01_list_only_selected_date(svc):
    book(svc, date="2026-12-14", name="김민지")
    book(svc, date="2026-12-15", name="박준호")
    result = svc.list_by_date("2026-12-14")
    assert result["date"] == "2026-12-14"
    assert [r["room"] for r in result["rooms"]] == ["A회의실", "B회의실", "C회의실"]
    items = room_items(result, "A회의실")
    assert [i["reserver_name"] for i in items] == ["김민지"]
    assert all("password_hash" not in i for i in items)


def test_AC_001_01_sorted_by_start_and_counted(svc):
    book(svc, start="13:00", end="14:00", name="나중")
    book(svc, start="09:00", end="10:00", name="먼저")
    result = svc.list_by_date("2026-12-14")
    a = next(r for r in result["rooms"] if r["room"] == "A회의실")
    assert a["count"] == 2
    assert [i["reserver_name"] for i in a["reservations"]] == ["먼저", "나중"]


def test_AC_001_02_empty_date_has_no_reservations(svc):
    result = svc.list_by_date("2030-01-01")
    assert all(r["count"] == 0 and r["reservations"] == [] for r in result["rooms"])
    assert len(result["rooms"]) == 3


def test_AC_002_01_book_free_slot_appears_in_list(svc):
    created = book(svc)
    assert created["status"] == "예약됨"
    items = room_items(svc.list_by_date("2026-12-14"), "A회의실")
    assert items == [{"id": created["id"], "start_time": "10:00",
                      "end_time": "11:00", "reserver_name": "홍길동"}]


@pytest.mark.parametrize("start,end", [
    ("10:00", "11:00"),  # 완전히 같음
    ("10:30", "11:30"),  # 뒤쪽 일부 겹침
    ("09:30", "10:30"),  # 앞쪽 일부 겹침
    ("10:30", "11:00"),  # 안에 포함
    ("09:00", "12:00"),  # 기존 예약을 감쌈
])
def test_AC_002_02_overlap_is_rejected_and_not_saved(svc, start, end):
    book(svc, start="10:00", end="11:00")
    with pytest.raises(OverlapError):
        book(svc, start=start, end=end, name="다른사람")
    items = room_items(svc.list_by_date("2026-12-14"), "A회의실")
    assert len(items) == 1 and items[0]["reserver_name"] == "홍길동"


def test_AC_002_02_other_room_or_date_is_allowed(svc):
    book(svc)
    book(svc, room="B회의실")
    book(svc, date="2026-12-15")


def test_AC_002_03_touching_reservations_are_saved(svc):
    book(svc, start="10:00", end="11:00")
    book(svc, start="11:00", end="12:00", name="뒤")
    book(svc, start="09:00", end="10:00", name="앞")
    items = room_items(svc.list_by_date("2026-12-14"), "A회의실")
    assert [i["start_time"] for i in items] == ["09:00", "10:00", "11:00"]


def test_AC_003_01_correct_password_cancels_and_keeps_record(svc, db_path):
    created = book(svc)
    result = svc.cancel(created["id"], "1234")
    assert result == {"id": created["id"], "status": "취소됨"}
    assert room_items(svc.list_by_date("2026-12-14"), "A회의실") == []
    conn = sqlite3.connect(db_path)
    status, cancelled_at, pw_hash = conn.execute(
        "SELECT status, cancelled_at, password_hash FROM reservations WHERE id=?",
        (created["id"],)).fetchone()
    conn.close()
    assert status == "취소됨" and cancelled_at is not None
    assert pw_hash != "1234"


def test_AC_003_01_cancelled_slot_can_be_rebooked(svc):
    created = book(svc)
    svc.cancel(created["id"], "1234")
    book(svc, name="새예약")
    items = room_items(svc.list_by_date("2026-12-14"), "A회의실")
    assert [i["reserver_name"] for i in items] == ["새예약"]


def test_AC_003_02_wrong_password_keeps_reservation(svc):
    created = book(svc)
    with pytest.raises(WrongPasswordError):
        svc.cancel(created["id"], "0000")
    assert len(room_items(svc.list_by_date("2026-12-14"), "A회의실")) == 1


def test_cancel_unknown_and_twice(svc):
    with pytest.raises(NotFoundError):
        svc.cancel(999, "1234")
    created = book(svc)
    svc.cancel(created["id"], "1234")
    with pytest.raises(AlreadyCancelledError):
        svc.cancel(created["id"], "1234")
