"""ReservationService: 겹침 판정, 저장, 조회, 취소."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from . import repository as repo
from .db import ROOMS, STATUS_BOOKED, STATUS_CANCELLED, connect, init_db
from .password_hasher import hash_password, verify_password


class ReservationError(Exception):
    """서비스 규칙 위반의 공통 부모."""


class OverlapError(ReservationError):
    pass


class NotFoundError(ReservationError):
    pass


class AlreadyCancelledError(ReservationError):
    pass


class WrongPasswordError(ReservationError):
    pass


class StorageError(Exception):
    """DB 저장·갱신 실패. 트랜잭션은 롤백되어 있다."""


def to_minutes(hhmm: str) -> int:
    hour, minute = hhmm.split(":")
    return int(hour) * 60 + int(minute)


def overlaps(new_start: int, new_end: int, old_start: int, old_end: int) -> bool:
    """끝 시간과 시작 시간이 같으면 겹치지 않는다."""
    return new_start < old_end and new_end > old_start


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


class ReservationService:
    def __init__(self, db_path):
        self.db_path = db_path

    def init(self):
        conn = connect(self.db_path)
        try:
            init_db(conn)
        finally:
            conn.close()

    @contextmanager
    def _write_tx(self):
        """BEGIN IMMEDIATE 쓰기 트랜잭션. 예외가 나면 롤백한다."""
        conn = None
        try:
            conn = connect(self.db_path)
            conn.execute("BEGIN IMMEDIATE")
            try:
                yield conn
                conn.execute("COMMIT")
            except sqlite3.Error as exc:
                self._rollback(conn)
                raise StorageError(str(exc)) from exc
            except BaseException:
                self._rollback(conn)
                raise
        except sqlite3.Error as exc:  # 연결·BEGIN 실패
            raise StorageError(str(exc)) from exc
        finally:
            if conn is not None:
                conn.close()

    @staticmethod
    def _rollback(conn):
        try:
            conn.execute("ROLLBACK")
        except sqlite3.Error:
            pass

    def create(self, room, date, start_time, end_time, reserver_name, cancel_password,
               purpose=None):
        purpose = purpose or None  # 빈 문자열은 null로 저장
        password_hash = hash_password(cancel_password)
        new_start, new_end = to_minutes(start_time), to_minutes(end_time)
        with self._write_tx() as conn:
            for old in repo.list_booked_by_room_date(conn, room, date):
                if overlaps(new_start, new_end,
                            to_minutes(old["start_time"]), to_minutes(old["end_time"])):
                    raise OverlapError()
            new_id = repo.insert(
                conn, room=room, date=date, start_time=start_time, end_time=end_time,
                reserver_name=reserver_name, purpose=purpose,
                password_hash=password_hash, created_at=_now(),
            )
        return {
            "id": new_id, "room": room, "date": date, "start_time": start_time,
            "end_time": end_time, "reserver_name": reserver_name,
            "purpose": purpose, "status": STATUS_BOOKED,
        }

    def list_by_date(self, date):
        try:
            conn = connect(self.db_path)
            try:
                rows = repo.list_booked_by_date(conn, date)
            finally:
                conn.close()
        except sqlite3.Error as exc:
            raise StorageError(str(exc)) from exc
        rooms = []
        for room in ROOMS:
            items = [
                {"id": r["id"], "start_time": r["start_time"],
                 "end_time": r["end_time"], "reserver_name": r["reserver_name"],
                 "purpose": r.get("purpose")}
                for r in rows if r["room"] == room
            ]
            rooms.append({"room": room, "count": len(items), "reservations": items})
        return {"date": date, "rooms": rooms}

    def cancel(self, reservation_id, cancel_password):
        with self._write_tx() as conn:
            row = repo.get(conn, reservation_id)
            if row is None:
                raise NotFoundError()
            if row["status"] != STATUS_BOOKED:
                raise AlreadyCancelledError()
            if not verify_password(cancel_password, row["password_hash"]):
                raise WrongPasswordError()
            if repo.mark_cancelled(conn, reservation_id, _now()) != 1:
                raise AlreadyCancelledError()
        return {"id": reservation_id, "status": STATUS_CANCELLED}
