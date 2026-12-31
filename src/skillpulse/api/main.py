import json
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from skillpulse.api import career
from skillpulse.api.analytics import router as analytics_router
from skillpulse.api.market import router
from skillpulse.api.prediction import router as prediction_router
from skillpulse.api.requirements import router as requirements_router
from skillpulse.api.statistics import router as statistics_router
from skillpulse.core.config import load_settings
from skillpulse.db.connection import connect

log = logging.getLogger("skillpulse")
log.setLevel(load_settings().log_level.value)
log.addHandler(logging.StreamHandler())
log.propagate = False


def create_app(engine: Engine | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.engine = engine or connect()
        app.state.career_reader = career.reader_engine()
        demo_url = os.getenv("SKILLPULSE_DEMO_DATABASE_URL")
        app.state.demo_engine = connect(demo_url) if demo_url else None
        try:
            yield
        finally:
            if app.state.demo_engine is not None:
                app.state.demo_engine.dispose()
            if app.state.career_reader is not None:
                app.state.career_reader.dispose()
            if engine is None:
                app.state.engine.dispose()

    app = FastAPI(
        title="SkillPulse AI",
        version="1.0.0",
        description="Observed posting analytics and separately labeled synthetic demonstrations.",
        lifespan=lifespan,
    )
    app.include_router(router, prefix="/api/v1")
    app.include_router(analytics_router, prefix="/api/v1")
    app.include_router(requirements_router, prefix="/api/v1")
    app.include_router(statistics_router, prefix="/api/v1")
    app.include_router(prediction_router, prefix="/api/v1")
    app.include_router(career.router, prefix="/api/v1")
    app.add_middleware(career.Limits)

    @app.middleware("http")
    async def record(request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        log.info(
            json.dumps(
                {
                    "event": "request",
                    "method": request.method,
                    "path": getattr(request.scope.get("route"), "path", "unmatched"),
                    "status": response.status_code,
                }
            )
        )
        return response

    @app.exception_handler(Exception)
    @app.exception_handler(StarletteHTTPException)
    @app.exception_handler(RequestValidationError)
    @app.exception_handler(SQLAlchemyError)
    async def failure(request: Request, error: Exception) -> JSONResponse:
        status, message = 500, "Unexpected error"
        if isinstance(error, SQLAlchemyError):
            status, message = 503, "Database unavailable"
        elif isinstance(error, RequestValidationError):
            status, message = 422, "Invalid request parameters"
        elif isinstance(error, StarletteHTTPException):
            status, message = error.status_code, str(error.detail)
        log.error(
            json.dumps(
                {
                    "event": "error",
                    "path": getattr(request.scope.get("route"), "path", "unmatched"),
                    "status": status,
                    "kind": type(error).__name__,
                }
            )
        )
        return JSONResponse({"detail": message}, status_code=status)

    @app.get("/api/v1/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/v1/ready")
    def ready() -> dict[str, str]:
        for db in (app.state.engine, app.state.demo_engine):
            if db is not None:
                check_schema(db)
        return {"status": "ready"}

    def check_schema(db: Engine) -> None:
        with db.connect() as c:
            if c.scalar(text("SELECT version_num FROM alembic_version")) != "0004":
                raise HTTPException(503, "Migration required")
            c.execute(text("SELECT id FROM job_postings LIMIT 0"))
            if c.dialect.name == "postgresql" and not c.scalar(
                text("SELECT 1 FROM pg_extension WHERE extname='vector'")
            ):
                raise HTTPException(503, "Vector extension required")

    return app


app = create_app()
