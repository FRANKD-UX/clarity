import logging
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.staticfiles import StaticFiles

from .config import ROOT, Config
from .db import Database
from .errors import Problem
from .providers.azure import AzureProvider
from .providers.base import Provider
from .routes import notes, projects, tasks, workspace

MAX_REQUEST_BYTES = 256000  # also permits escaped Unicode for the full note limit
log = logging.getLogger("clarity")


def rejection(status, code, message):
    return JSONResponse({"error": {"code": code, "message": message, "retryable": False}}, status)


class LocalWrites:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] != "http"
            or scope["method"] not in {"POST", "PUT", "PATCH", "DELETE"}
            or not scope["path"].startswith("/api/")
        ):
            return await self.app(scope, receive, send)
        headers = dict(scope["headers"])
        origin = headers.get(b"origin", b"").decode("latin-1")
        host = headers.get(b"host", b"").decode("latin-1").lower()
        try:
            parsed = urlsplit(origin)
            allowed = (
                parsed.scheme == scope["scheme"]
                and parsed.netloc.lower() == host
                and not (parsed.path or parsed.query or parsed.fragment)
            )
        except ValueError:
            allowed = False
        if (origin and not allowed) or headers.get(b"sec-fetch-site") == b"cross-site":
            return await rejection(403, "INVALID_ORIGIN", "Open Clarity directly to make changes.")(
                scope, receive, send
            )
        content_type = headers.get(b"content-type", b"").split(b";", 1)[0].strip().lower()
        if scope["method"] != "DELETE" and content_type != b"application/json":
            return await rejection(415, "JSON_REQUIRED", "Send changes as application/json.")(
                scope, receive, send
            )
        body = bytearray()
        while True:
            event = await receive()
            if event["type"] == "http.disconnect":
                return
            chunk = event.get("body", b"")
            if len(body) + len(chunk) > MAX_REQUEST_BYTES:
                return await rejection(
                    413, "INPUT_TOO_LARGE", "This request exceeds the size limit."
                )(scope, receive, send)
            body.extend(chunk)
            if not event.get("more_body"):
                break
        if body and content_type != b"application/json":
            return await rejection(415, "JSON_REQUIRED", "Send changes as application/json.")(
                scope, receive, send
            )

        async def replay():
            nonlocal body
            if body is None:
                return await receive()
            event = {"type": "http.request", "body": bytes(body), "more_body": False}
            body = None
            return event

        return await self.app(scope, replay, send)


def create_app(
    config: Config | None = None, provider: Provider | None = None, static: Path | None = None
):
    config = config or Config()
    database = Database(config)

    @asynccontextmanager
    async def lifespan(_app):
        database.migrate()
        yield
        database.engine.dispose()

    app = FastAPI(title="Clarity", version="1.0", lifespan=lifespan, docs_url=None, redoc_url=None)
    app.state.config = config
    app.state.db = database
    app.state.provider = provider or AzureProvider(config)
    app.state.inferences = notes.InferenceGuard()
    app.add_middleware(LocalWrites)
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "[::1]", "testserver"]
    )

    @app.exception_handler(Problem)
    async def known(_request: Request, error: Problem):
        return JSONResponse({"error": error.error}, error.status)

    @app.exception_handler(RequestValidationError)
    async def validation(_request: Request, exc: RequestValidationError):
        issue = exc.errors()[0]
        loc = issue["loc"]
        field = next(
            (
                item
                for item in reversed(loc)
                if isinstance(item, str)
                and item
                in {
                    "displayName",
                    "timezone",
                    "theme",
                    "title",
                    "body",
                    "owner",
                    "author",
                    "referenceDate",
                    "dueDate",
                    "projectId",
                    "name",
                    "colour",
                    "priority",
                    "status",
                    "revision",
                    "summary",
                    "keyPoints",
                }
            ),
            None,
        )
        messages = {
            "missing": "This field is required.",
            "string_too_long": "This text is too long.",
            "string_too_short": "Enter a value.",
            "extra_forbidden": "Unknown fields are not allowed.",
            "json_invalid": "The request is not valid JSON.",
        }
        message = messages.get(
            issue["type"],
            {
                "timezone": "Use a valid IANA timezone, such as Africa/Johannesburg.",
                "dueDate": "Use a valid calendar date in YYYY-MM-DD format.",
                "referenceDate": "Use a valid calendar date in YYYY-MM-DD format.",
            }.get(field, "Check the value and try again."),
        )
        return rejection(422, "VALIDATION_ERROR", f"{field}: {message}" if field else message)

    @app.exception_handler(HTTPException)
    async def http_error(_request: Request, exc: HTTPException):
        code, message = (
            ("NOT_FOUND", "This address does not exist.")
            if exc.status_code == 404
            else ("HTTP_ERROR", "This request could not be completed.")
        )
        return rejection(exc.status_code, code, message)

    @app.exception_handler(SQLAlchemyError)
    async def database_error(_request: Request, exc: SQLAlchemyError):
        log.error("Local storage operation failed: %s", type(exc).__name__)
        return await known(
            _request,
            Problem(
                503,
                "STORAGE_UNAVAILABLE",
                "The workspace could not save or load data. Try again.",
                True,
            ),
        )

    for router in (workspace.router, notes.router, tasks.router, projects.router):
        app.include_router(router, prefix="/api")

    @app.api_route(
        "/api/{path:path}",
        methods=["GET", "HEAD", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        include_in_schema=False,
    )
    def api_not_found(path: str):
        raise HTTPException(404)

    dist = static or ROOT / "frontend/dist"
    if (dist / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path == "api" or path.startswith("api/") or not (dist / "index.html").is_file():
            raise HTTPException(404)
        return FileResponse(dist / "index.html", headers={"Cache-Control": "no-cache"})

    return app


app = create_app()
