import os
from collections import deque
from time import monotonic
from threading import Lock
from html import escape
from urllib.parse import urlsplit
from pathlib import Path

from fastapi import FastAPI, Response
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from .agent import ask

app = FastAPI(title="Tomato Boost Analyst")
ROOT = Path(__file__).resolve().parents[1]


class AnalystLimit:
    """One shared rolling limit per process. No reliance on forwarded client IPs."""

    def __init__(self, app, limit):
        self.app = app
        self.limit = limit
        self.recent = deque()
        self.lock = Lock()
        self.active = 0

    async def __call__(self, scope, receive, send):
        if (scope["type"] != "http" or scope["method"] != "POST"
                or scope["path"].rstrip("/") not in ("/api/ask", "/api/visualize")):
            return await self.app(scope, receive, send)
        with self.lock:
            now = monotonic()
            while self.recent and self.recent[0] <= now - 60:
                self.recent.popleft()
            if len(self.recent) >= self.limit:
                retry = int(60 - (now - self.recent[0])) + 1
            elif self.active >= 2:
                retry = 3
            else:
                retry = 0
                self.active += 1
                self.recent.append(now)
        if retry:
            response = JSONResponse(
                {"answer": "The analyst is busy. Please retry shortly.", "value": None, "sql": None},
                status_code=429, headers={"Retry-After": str(retry), "Cache-Control": "no-store"},
            )
            return await response(scope, receive, send)
        try:
            await self.app(scope, receive, send)
        finally:
            with self.lock:
                self.active -= 1


rate = int(os.getenv("TOMATO_RATE_PER_MINUTE", "0"))
if rate > 0:
    app.add_middleware(AnalystLimit, limit=rate)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def home():
    page = (ROOT / "frontend/home.html").read_text(encoding="utf-8")
    for role, port in (("INTERNAL", 8501), ("RESTAURANT", 8502)):
        url = os.getenv(f"TOMATO_{role}_URL", f"http://127.0.0.1:{port}").rstrip("/")
        parts = urlsplit(url)
        if (parts.scheme not in ("http", "https") or not parts.hostname or parts.query
                or parts.fragment or parts.username is not None or "\\" in url):
            raise ValueError("Expected a dashboard base URL")
        page = page.replace("{{" + role + "}}", escape(url))
    return HTMLResponse(page, headers={
        "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'",
        "Referrer-Policy": "no-referrer",
        "X-Content-Type-Options": "nosniff",
    })


@app.get("/report.pdf", include_in_schema=False)
def report():
    return FileResponse(ROOT / "reports/submission_report.pdf", media_type="application/pdf")


@app.get("/executive.pdf", include_in_schema=False)
def brief():
    return FileResponse(ROOT / "reports/executive_readout.pdf", media_type="application/pdf")


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=500)


class Answer(BaseModel):
    answer: str
    value: int | float | str | None
    sql: str | None


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(
        status_code=422,
        content=dict(answer="Send one nonempty question of up to 500 characters.", value=None, sql=None),
    )


# Keep the three fields expected by the evaluator. Charts use /api/visualize.
@app.post("/api/ask", response_model=Answer)
def endpoint(body: Question, response: Response):
    response.headers["Cache-Control"] = "no-store"
    return ask(body.question)


@app.post("/api/visualize")
def visualize(body: Question, response: Response):
    from .chart_generator import analyze

    response.headers["Cache-Control"] = "no-store"
    return analyze(body.question)


@app.get("/health")
def health():
    """Report local database readiness without leaking paths or probing a paid provider."""
    from .database import connect

    try:
        with connect() as db:
            for table in (
                "clean.orders",
                "clean.ad_clicks",
                "clean.restaurants",
                "clean.calendar",
                "analysis.campaign_day",
                "analysis.orders_city_day",
            ):
                if not db.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone():
                    raise ValueError("Empty analytical source")
    except Exception:
        return JSONResponse(status_code=503, content={"status": "unavailable"})
    return {"status": "ready"}
