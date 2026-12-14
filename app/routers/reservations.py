"""예약 조회·생성·취소 엔드포인트."""
from typing import Optional

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from ..schemas import (
    DATE_MESSAGE, CancelRequest, CancelResponse, ReservationCreate,
    ReservationCreated, ReservationList, is_valid_date,
)
from ..service import (
    AlreadyCancelledError, NotFoundError, OverlapError, ReservationService,
    StorageError, WrongPasswordError,
)

OVERLAP_MESSAGE = "이미 예약된 시간입니다"
INVALID_INPUT_MESSAGE = "입력 내용을 확인해 주세요"
SAVE_FAIL_MESSAGE = "저장에 실패했습니다. 다시 시도해 주세요"
WRONG_PASSWORD_MESSAGE = "비밀번호가 맞지 않습니다"
NOT_FOUND_MESSAGE = "예약을 찾을 수 없습니다"
ALREADY_CANCELLED_MESSAGE = "이미 취소된 예약입니다"
CANCEL_FAIL_MESSAGE = "취소하지 못했습니다. 다시 시도해 주세요"
LOAD_FAIL_MESSAGE = "예약 현황을 불러오지 못했습니다. 다시 시도해 주세요"


def error_response(status: int, message: str, errors=None) -> JSONResponse:
    body = {"message": message}
    if errors is not None:
        body["errors"] = errors
    return JSONResponse(status_code=status, content=body)


def build_router(service: ReservationService) -> APIRouter:
    router = APIRouter()

    @router.get("/api/reservations", response_model=ReservationList)
    def list_reservations(date: Optional[str] = Query(None)):
        if not is_valid_date(date):
            return error_response(422, DATE_MESSAGE)
        try:
            return service.list_by_date(date)
        except StorageError:
            return error_response(500, LOAD_FAIL_MESSAGE)

    @router.post("/api/reservations", status_code=201, response_model=ReservationCreated)
    def create_reservation(payload: ReservationCreate):
        # TODO(결정 필요): 지난 날짜·시간 예약 허용 여부(제안: 422로 거절). 현재는 제한 없음.
        try:
            return service.create(
                payload.room, payload.date, payload.start_time, payload.end_time,
                payload.reserver_name, payload.cancel_password, payload.purpose,
            )
        except OverlapError:
            return error_response(409, OVERLAP_MESSAGE)
        except StorageError:
            return error_response(500, SAVE_FAIL_MESSAGE)

    @router.post("/api/reservations/{reservation_id}/cancel", response_model=CancelResponse)
    def cancel_reservation(reservation_id: int, payload: CancelRequest):
        # TODO(결정 필요): 비밀번호 연속 오류 시 시도 제한(제안: 5회 오류 시 10분 429).
        # TODO(결정 필요): 이미 지난 예약의 취소 허용 여부(제안: 제한 없음). 현재는 제한 없음.
        try:
            return service.cancel(reservation_id, payload.cancel_password)
        except NotFoundError:
            return error_response(404, NOT_FOUND_MESSAGE)
        except AlreadyCancelledError:
            return error_response(409, ALREADY_CANCELLED_MESSAGE)
        except WrongPasswordError:
            return error_response(403, WRONG_PASSWORD_MESSAGE)
        except StorageError:
            return error_response(500, CANCEL_FAIL_MESSAGE)

    return router
