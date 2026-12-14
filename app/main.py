"""FastAPI 앱: 예약 API, /health, /version, React 정적 파일 제공."""
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .db import get_db_path
from .schemas import (
    DATE_MESSAGE, END_BEFORE_START_MESSAGE, PASSWORD_MESSAGE, CancelRequest,
    ReservationCreate, is_valid_date,
)
from .service import (
    AlreadyCancelledError, NotFoundError, OverlapError, ReservationService,
    StorageError, WrongPasswordError,
)

DEFAULT_STATIC_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"

OVERLAP_MESSAGE = "이미 예약된 시간입니다"
INVALID_INPUT_MESSAGE = "입력 내용을 확인해 주세요"
SAVE_FAIL_MESSAGE = "저장하지 못했습니다. 다시 시도해 주세요"
WRONG_PASSWORD_MESSAGE = "비밀번호가 맞지 않습니다"
NOT_FOUND_MESSAGE = "예약을 찾을 수 없습니다"
ALREADY_CANCELLED_MESSAGE = "이미 취소된 예약입니다"
CANCEL_FAIL_MESSAGE = "취소하지 못했습니다. 다시 시도해 주세요"
LOAD_FAIL_MESSAGE = "예약 현황을 불러오지 못했습니다. 다시 시도해 주세요"


def _error(status: int, message: str, errors=None) -> JSONResponse:
    body = {"message": message}
    if errors is not None:
        body["errors"] = errors
    return JSONResponse(status_code=status, content=body)


def create_app(db_path: Optional[str] = None, static_dir: Optional[str] = None) -> FastAPI:
    service = ReservationService(get_db_path(db_path))
    static_path = Path(static_dir or os.environ.get("STATIC_DIR") or DEFAULT_STATIC_DIR)

    @asynccontextmanager
    async def lifespan(_app):
        parent = os.path.dirname(os.path.abspath(service.db_path))
        os.makedirs(parent, exist_ok=True)
        service.init()
        print(f"서버가 시작되었습니다: http://localhost:{os.environ.get('PORT', '8000')}",
              flush=True)
        yield

    app = FastAPI(title="회의실 예약 서비스", lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        errors = []
        for err in exc.errors():
            loc = [str(p) for p in err.get("loc", ()) if p not in ("body", "query", "path")]
            msg = str(err.get("msg", "")).removeprefix("Value error, ")
            errors.append({"field": ".".join(loc), "message": msg})
        path = request.url.path
        if path.endswith("/cancel") and not any(e["field"] == "reservation_id" for e in errors):
            return _error(422, PASSWORD_MESSAGE, errors)
        if any(e["message"] == END_BEFORE_START_MESSAGE for e in errors):
            return _error(422, END_BEFORE_START_MESSAGE, errors)
        return _error(422, INVALID_INPUT_MESSAGE, errors)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/version")
    def version():
        return {"sha": os.environ.get("GIT_SHA", "")}

    @app.get("/api/reservations")
    def list_reservations(date: Optional[str] = Query(None)):
        if not is_valid_date(date):
            return _error(422, DATE_MESSAGE)
        try:
            return service.list_by_date(date)
        except StorageError:
            return _error(500, LOAD_FAIL_MESSAGE)

    @app.post("/api/reservations", status_code=201)
    def create_reservation(payload: ReservationCreate):
        # TODO(결정 필요): 지난 날짜·시간 예약 허용 여부(제안: 422로 거절). 현재는 제한 없음.
        try:
            return service.create(
                payload.room, payload.date, payload.start_time, payload.end_time,
                payload.reserver_name, payload.cancel_password,
            )
        except OverlapError:
            return _error(409, OVERLAP_MESSAGE)
        except StorageError:
            return _error(500, SAVE_FAIL_MESSAGE)

    @app.post("/api/reservations/{reservation_id}/cancel")
    def cancel_reservation(reservation_id: int, payload: CancelRequest):
        # TODO(결정 필요): 비밀번호 연속 오류 시 시도 제한(제안: 5회 오류 시 10분 429).
        # TODO(결정 필요): 이미 지난 예약의 취소 허용 여부(제안: 제한 없음). 현재는 제한 없음.
        try:
            return service.cancel(reservation_id, payload.cancel_password)
        except NotFoundError:
            return _error(404, NOT_FOUND_MESSAGE)
        except AlreadyCancelledError:
            return _error(409, ALREADY_CANCELLED_MESSAGE)
        except WrongPasswordError:
            return _error(403, WRONG_PASSWORD_MESSAGE)
        except StorageError:
            return _error(500, CANCEL_FAIL_MESSAGE)

    @app.get("/", include_in_schema=False)
    def index():
        index_file = static_path / "index.html"
        if index_file.is_file():
            return FileResponse(index_file)
        return HTMLResponse(
            "<h1>화면이 아직 빌드되지 않았습니다</h1>"
            "<p>frontend에서 npm run build를 실행하세요.</p>",
            status_code=503,
        )

    assets_dir = static_path / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
