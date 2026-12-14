"""FastAPI 앱: 예약 API, /health, /version, React 정적 파일 제공."""
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from .db import get_db_path
from .routers.reservations import INVALID_INPUT_MESSAGE, build_router, error_response
from .schemas import END_BEFORE_START_MESSAGE, PASSWORD_MESSAGE, PURPOSE_MESSAGE
from .service import ReservationService

DEFAULT_STATIC_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"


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
            return error_response(422, PASSWORD_MESSAGE, errors)
        messages = [e["message"] for e in errors]
        if END_BEFORE_START_MESSAGE in messages:
            return error_response(422, END_BEFORE_START_MESSAGE, errors)
        if PURPOSE_MESSAGE in messages:
            return error_response(422, PURPOSE_MESSAGE, errors)
        return error_response(422, INVALID_INPUT_MESSAGE, errors)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/version")
    def version():
        return {"sha": os.environ.get("GIT_SHA", "")}

    app.include_router(build_router(service))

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
