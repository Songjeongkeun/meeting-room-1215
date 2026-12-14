"""요청 검증 모델과 응답 모델."""
import datetime as dt
import re
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

END_BEFORE_START_MESSAGE = "끝 시간은 시작 시간보다 늦어야 합니다"
TIME_RANGE_MESSAGE = "시간은 09:00부터 18:00까지 30분 단위로 입력해 주세요"
DATE_MESSAGE = "날짜 형식이 올바르지 않습니다"
NAME_MESSAGE = "예약자 이름은 1자 이상 20자 이하로 입력해 주세요"
PASSWORD_MESSAGE = "취소 비밀번호는 숫자 4자리입니다"
PURPOSE_MESSAGE = "회의 목적은 30자 이하로 입력해 주세요"

OPEN_MINUTES = 9 * 60
CLOSE_MINUTES = 18 * 60
STEP_MINUTES = 30
PURPOSE_MAX_LENGTH = 30

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$", re.ASCII)
_TIME_RE = re.compile(r"^\d{2}:\d{2}$", re.ASCII)
_PASSWORD_RE = re.compile(r"^[0-9]{4}$")

RoomName = Literal["A회의실", "B회의실", "C회의실"]


def is_valid_date(value) -> bool:
    if not isinstance(value, str) or not _DATE_RE.match(value):
        return False
    try:
        dt.datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return False
    return True


def _minutes(value: str) -> int:
    hour, minute = value.split(":")
    return int(hour) * 60 + int(minute)


def _check_time(value: str) -> str:
    if not _TIME_RE.match(value):
        raise ValueError(TIME_RANGE_MESSAGE)
    minutes = _minutes(value)
    if minutes < OPEN_MINUTES or minutes > CLOSE_MINUTES or minutes % STEP_MINUTES:
        raise ValueError(TIME_RANGE_MESSAGE)
    return value


# ---- 요청 모델 ----

class ReservationCreate(BaseModel):
    room: RoomName
    date: str
    start_time: str
    end_time: str
    reserver_name: str = Field(min_length=1, max_length=20)
    cancel_password: str
    purpose: Optional[str] = None  # 선택 입력, 30자 이하. 빈 문자열은 null.

    @field_validator("date")
    @classmethod
    def _date(cls, v):
        if not is_valid_date(v):
            raise ValueError(DATE_MESSAGE)
        return v

    @field_validator("start_time", "end_time")
    @classmethod
    def _time(cls, v):
        return _check_time(v)

    @field_validator("reserver_name")
    @classmethod
    def _name(cls, v):
        v = v.strip()
        if not 1 <= len(v) <= 20:
            raise ValueError(NAME_MESSAGE)
        return v

    @field_validator("cancel_password")
    @classmethod
    def _password(cls, v):
        if not _PASSWORD_RE.match(v):
            raise ValueError(PASSWORD_MESSAGE)
        return v

    @field_validator("purpose")
    @classmethod
    def _purpose(cls, v):
        if v is None:
            return None
        v = v.strip()
        if not v:
            return None
        if len(v) > PURPOSE_MAX_LENGTH:
            raise ValueError(PURPOSE_MESSAGE)
        return v

    @model_validator(mode="after")
    def _order(self):
        if _minutes(self.end_time) <= _minutes(self.start_time):
            raise ValueError(END_BEFORE_START_MESSAGE)
        return self


class CancelRequest(BaseModel):
    cancel_password: str

    @field_validator("cancel_password")
    @classmethod
    def _password(cls, v):
        if not _PASSWORD_RE.match(v):
            raise ValueError(PASSWORD_MESSAGE)
        return v


# ---- 응답 모델 (비밀번호·해시는 어디에도 없다) ----

class ReservationItem(BaseModel):
    id: int
    start_time: str
    end_time: str
    reserver_name: str
    purpose: Optional[str] = None  # 입력하지 않았으면 null


class RoomReservations(BaseModel):
    room: str
    count: int
    reservations: List[ReservationItem]


class ReservationList(BaseModel):
    date: str
    rooms: List[RoomReservations]


class ReservationCreated(BaseModel):
    id: int
    room: str
    date: str
    start_time: str
    end_time: str
    reserver_name: str
    purpose: Optional[str] = None
    status: str


class CancelResponse(BaseModel):
    id: int
    status: str
