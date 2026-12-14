import sqlite3

import pytest

from app import repository as repo
from app.db import connect, init_db
from app.password_hasher import hash_password, verify_password


@pytest.fixture
def conn(tmp_path):
    c = connect(str(tmp_path / "repo.db"))
    init_db(c)
    yield c
    c.close()


def add(conn, **over):
    values = dict(room="A회의실", date="2026-12-14", start_time="10:00", end_time="11:00",
                  reserver_name="홍길동", password_hash=hash_password("1234"),
                  created_at="2026-12-01 00:00:00", purpose=None)
    values.update(over)
    return repo.insert(conn, **values)


def test_hash_differs_from_plain_and_verifies():
    stored = hash_password("1234")
    assert "1234" not in stored.split("$")[-1] and stored != "1234"
    assert verify_password("1234", stored)
    assert not verify_password("0000", stored)
    assert hash_password("1234") != stored  # 솔트가 달라 매번 다르다


def test_insert_and_list_by_date_includes_purpose(conn):
    add(conn, purpose="주간 업무 회의")
    add(conn, start_time="12:00", end_time="13:00")
    add(conn, date="2026-12-15")
    rows = repo.list_booked_by_date(conn, "2026-12-14")
    assert [r["start_time"] for r in rows] == ["10:00", "12:00"]
    assert rows[0]["purpose"] == "주간 업무 회의"
    assert rows[1]["purpose"] is None
    assert all(r["status"] == "예약됨" for r in rows)


def test_cancel_keeps_record_and_excludes_from_listing(conn):
    rid = add(conn)
    assert repo.mark_cancelled(conn, rid, "2026-12-02 00:00:00") == 1
    assert repo.list_booked_by_date(conn, "2026-12-14") == []
    assert repo.list_booked_by_room_date(conn, "A회의실", "2026-12-14") == []
    row = repo.get(conn, rid)
    assert row["status"] == "취소됨" and row["cancelled_at"] == "2026-12-02 00:00:00"
    # 이미 취소된 예약은 다시 갱신되지 않는다
    assert repo.mark_cancelled(conn, rid, "2026-12-03 00:00:00") == 0


def test_purpose_longer_than_30_rejected_by_check_constraint(conn):
    add(conn, purpose="가" * 30)
    with pytest.raises(sqlite3.IntegrityError):
        add(conn, start_time="12:00", end_time="13:00", purpose="가" * 31)


def test_init_db_adds_purpose_column_to_old_schema(tmp_path):
    path = str(tmp_path / "old.db")
    old = sqlite3.connect(path)
    old.execute(
        "CREATE TABLE reservations (id INTEGER PRIMARY KEY AUTOINCREMENT, room TEXT NOT NULL,"
        " date TEXT NOT NULL, start_time TEXT NOT NULL, end_time TEXT NOT NULL,"
        " reserver_name TEXT NOT NULL, password_hash TEXT NOT NULL, status TEXT NOT NULL,"
        " created_at TEXT NOT NULL, cancelled_at TEXT)"
    )
    old.commit()
    old.close()
    c = connect(path)
    init_db(c)
    assert "purpose" in [r["name"] for r in c.execute("PRAGMA table_info(reservations)")]
    c.close()
