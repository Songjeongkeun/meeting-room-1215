"""ReservationRepository: reservations 테이블 접근. 트랜잭션은 호출하는 쪽(service)이 관리한다."""
from .db import STATUS_BOOKED, STATUS_CANCELLED


def insert(conn, *, room, date, start_time, end_time, reserver_name,
           password_hash, created_at, purpose=None):
    cur = conn.execute(
        "INSERT INTO reservations (room, date, start_time, end_time, reserver_name,"
        " purpose, password_hash, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (room, date, start_time, end_time, reserver_name, purpose, password_hash,
         STATUS_BOOKED, created_at),
    )
    return cur.lastrowid


def get(conn, reservation_id):
    row = conn.execute(
        "SELECT * FROM reservations WHERE id = ?", (reservation_id,)
    ).fetchone()
    return dict(row) if row else None


def list_booked_by_room_date(conn, room, date):
    """겹침 판정용: 같은 회의실·날짜의 '예약됨' 예약."""
    rows = conn.execute(
        "SELECT * FROM reservations WHERE date = ? AND room = ? AND status = ?"
        " ORDER BY start_time, id",
        (date, room, STATUS_BOOKED),
    ).fetchall()
    return [dict(r) for r in rows]


def list_booked_by_date(conn, date):
    """예약 현황용: 날짜의 '예약됨' 예약(회의 목적 포함)."""
    rows = conn.execute(
        "SELECT * FROM reservations WHERE date = ? AND status = ?"
        " ORDER BY start_time, id",
        (date, STATUS_BOOKED),
    ).fetchall()
    return [dict(r) for r in rows]


def mark_cancelled(conn, reservation_id, cancelled_at):
    """취소한 예약도 삭제하지 않고 상태만 바꾼다. 예약됨 상태일 때만 갱신한다."""
    cur = conn.execute(
        "UPDATE reservations SET status = ?, cancelled_at = ?"
        " WHERE id = ? AND status = ?",
        (STATUS_CANCELLED, cancelled_at, reservation_id, STATUS_BOOKED),
    )
    return cur.rowcount
