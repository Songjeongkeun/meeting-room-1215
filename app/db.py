"""SQLite 연결과 reservations 테이블 생성."""
import os
import sqlite3

DEFAULT_DB_PATH = "reservations.db"

ROOMS = ("A회의실", "B회의실", "C회의실")
STATUS_BOOKED = "예약됨"
STATUS_CANCELLED = "취소됨"
PURPOSE_MAX_LENGTH = 30

SCHEMA = """
CREATE TABLE IF NOT EXISTS reservations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room TEXT NOT NULL CHECK (room IN ('A회의실', 'B회의실', 'C회의실')),
    date TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    reserver_name TEXT NOT NULL CHECK (length(reserver_name) BETWEEN 1 AND 20),
    purpose TEXT CHECK (purpose IS NULL OR length(purpose) <= 30),
    password_hash TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('예약됨', '취소됨')),
    created_at TEXT NOT NULL,
    cancelled_at TEXT,
    CHECK (end_time > start_time)
);
CREATE INDEX IF NOT EXISTS idx_reservations_date_room_status
    ON reservations (date, room, status);
"""


def get_db_path(db_path=None):
    """명시한 경로 > 환경변수 DB_PATH > 기본값 순으로 DB 경로를 정한다."""
    return db_path or os.environ.get("DB_PATH") or DEFAULT_DB_PATH


def connect(db_path):
    """수동 트랜잭션(BEGIN IMMEDIATE)을 쓰기 위해 autocommit 모드로 연결한다."""
    conn = sqlite3.connect(db_path, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn):
    conn.executescript(SCHEMA)
    # 회의 목적 컬럼이 없던 예전 DB 파일을 위한 보정(데이터는 그대로 둔다).
    columns = [row["name"] for row in conn.execute("PRAGMA table_info(reservations)")]
    if "purpose" not in columns:
        conn.execute(
            "ALTER TABLE reservations ADD COLUMN purpose TEXT "
            "CHECK (purpose IS NULL OR length(purpose) <= 30)"
        )
