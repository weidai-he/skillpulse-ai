"""Read-only career API with bounded bodies and no resume storage."""

import os
from collections import deque
from collections.abc import Iterator
from threading import Lock
from time import monotonic
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy import Connection, create_engine, text
from starlette.concurrency import run_in_threadpool
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from skillpulse.ai.copilot import Question, answer
from skillpulse.ai.resume import MAX_BYTES, Resume, match, parse
from skillpulse.ai.search import Filters, Row, Search, provenance, retrieve
from skillpulse.ai.tools import prediction
from skillpulse.api.prediction import Posting

router = APIRouter(prefix="/career", tags=["career"])


class Limits:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self.times: deque[float] = deque()
        self.lock = Lock()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith(
            ("/api/v1/career", "/api/v1/predictions")
        ):
            return await self.app(scope, receive, send)
        now = monotonic()
        with self.lock:
            while self.times and now - self.times[0] >= 60:
                self.times.popleft()
            limited = len(self.times) >= 30
            if not limited:
                self.times.append(now)
        if limited:
            return await JSONResponse({"detail": "Request limit reached"}, 429)(
                scope, receive, send
            )
        limit = MAX_BYTES if "/upload/" in scope["path"] else 128000
        buf = bytearray()
        while True:
            msg = await receive()
            if msg["type"] == "http.disconnect":
                return
            if len(buf) + len(msg.get("body", b"")) > limit:
                return await JSONResponse({"detail": "Upload too large"}, 413)(
                    scope, receive, send
                )
            buf.extend(msg.get("body", b""))
            if not msg.get("more_body"):
                break
        body = bytes(buf)

        async def replay() -> Message:
            nonlocal body
            payload, body = body, b""
            return {"type": "http.request", "body": payload, "more_body": False}

        await self.app(scope, replay, send)


def reader(request: Request) -> Iterator[Connection]:
    engine = getattr(request.app.state, "career_reader", None)
    if engine is None:
        engine = request.app.state.engine
        if engine.dialect.name == "postgresql":
            raise HTTPException(503, "Configure a dedicated read-only career database")
    with engine.connect() as c:
        pg = c.dialect.name == "postgresql"
        try:
            if pg:
                c.exec_driver_sql(
                    "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"
                )
                c.exec_driver_sql("SET LOCAL statement_timeout = '8s'")
                if c.scalar(
                    text(
                        "SELECT has_table_privilege(current_user,'career_documents','INSERT,UPDATE,DELETE,TRUNCATE') OR has_table_privilege(current_user,'career_tags','INSERT,UPDATE,DELETE,TRUNCATE')"
                    )
                ):
                    raise HTTPException(503, "Career reader must have SELECT only")
            else:
                c.exec_driver_sql("PRAGMA query_only=ON")
                c.exec_driver_sql("BEGIN")
            yield c
        except (LookupError, OSError, ImportError) as exc:
            raise HTTPException(503, "Career evidence unavailable") from exc
        finally:
            c.rollback()
            if not pg:
                c.exec_driver_sql("PRAGMA query_only=OFF")


def reader_engine() -> object:
    url = os.getenv("SKILLPULSE_CAREER_READER_URL")
    return create_engine(url, hide_parameters=True) if url else None


db = Depends(reader)


@router.post("/search")
def search(q: Search, c: Connection = db) -> Row:
    return {
        "context": provenance(c, q.filters),
        "method": q.method,
        "results": retrieve(c, q),
    }


@router.post("/match")
def compare(resume: Resume, c: Connection = db) -> Row:
    return match(c, resume)


@router.post("/upload/{kind}")
async def upload(
    kind: Literal["pdf", "docx"],
    request: Request,
    filters: Annotated[Filters, Query()],
    c: Connection = db,
) -> Row:
    try:
        resume = Resume(
            text=await run_in_threadpool(parse, await request.body(), kind),
            filters=filters,
        )
    except Exception:  # noqa: BLE001 - never echo parser diagnostics or personal data.
        raise HTTPException(422, "Invalid or unsupported document") from None
    return await run_in_threadpool(match, c, resume)


@router.post("/ask")
def ask(question: Question, c: Connection = db) -> Row:
    return answer(c, question)


@router.post("/prediction")
def model(post: Posting) -> Row:
    try:
        return prediction(post)
    except LookupError:
        raise HTTPException(503, "No reviewed evidence for this model") from None
