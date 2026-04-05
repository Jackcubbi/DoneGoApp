import sys
import os
import traceback
import signal
import asyncio
import threading
from datetime import datetime

app_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(app_dir)
sys.path.insert(0, app_dir)

# ── Logging ───────────────────────────────────────────────────────────────────
_log_path = os.path.join(app_dir, "startup.log")

def _log(msg):
    with open(_log_path, "a", encoding="utf-8") as _f:
        _f.write(f"[{datetime.now().strftime('%H:%M:%S')}][pid={os.getpid()}] {msg}\n")

def _on_sigterm(sig, frame):
    _log("SIGTERM received - process stopping")
    sys.exit(0)

signal.signal(signal.SIGTERM, _on_sigterm)

with open(_log_path, "a", encoding="utf-8") as _f:
    _f.write(f"\n{'='*60}\n=== Startup {datetime.now()} (pid={os.getpid()}) ===\n")

# ── HTTP status phrases (module-level constant) ───────────────────────────────
_HTTP_PHRASES = {
    200: "OK", 201: "Created", 204: "No Content",
    400: "Bad Request", 401: "Unauthorized", 403: "Forbidden",
    404: "Not Found", 405: "Method Not Allowed",
    422: "Unprocessable Entity", 500: "Internal Server Error",
}

try:
    # ── Config & database ─────────────────────────────────────────────────────
    from app.config import settings

    # Ensure the SQLite database directory exists before engine creation
    _db_url = settings.DATABASE_URL
    if _db_url.startswith("sqlite:///"):
        _db_file = _db_url[len("sqlite:///"):]
        if not _db_file.startswith(":"):           # skip :memory:
            _db_file = os.path.join(app_dir, _db_file) if not os.path.isabs(_db_file) else _db_file
            _db_dir = os.path.dirname(_db_file)
            if _db_dir:
                os.makedirs(_db_dir, exist_ok=True)
                _log(f"DB dir ensured: {_db_dir}")

    from app.database import engine, Base
    import app.models  # registers all ORM models with Base metadata
    from app.models.work_code import WorkCode
    from sqlalchemy import text
    from sqlalchemy.orm import Session

    # ── Schema migrations (idempotent ALTER TABLE) ────────────────────────────
    Base.metadata.create_all(bind=engine)

    _NEW_COLUMNS = [
        ("work_entries",   "area",           "VARCHAR"),
        ("work_entries",   "objects",         "VARCHAR"),
        ("work_entries",   "description",     "VARCHAR"),
        ("weekly_reports", "project_id",      "INTEGER"),
        ("work_codes",     "description_fi",  "VARCHAR"),
        ("work_entries",   "objects_fi",      "VARCHAR"),
        ("projects",       "hour_price",      "REAL"),
        ("projects",       "m2_price",        "REAL"),
    ]

    with engine.connect() as _conn:
        for _table, _col, _col_type in _NEW_COLUMNS:
            try:
                _conn.execute(text(f"ALTER TABLE {_table} ADD COLUMN {_col} {_col_type}"))
                _conn.commit()
            except Exception:
                pass  # column already exists
        _orphans = _conn.execute(text("""
            SELECT id FROM weekly_reports
            WHERE project_id IS NULL
               OR project_id NOT IN (SELECT id FROM projects)
        """)).fetchall()
        if _orphans:
            _ids = ",".join(str(r[0]) for r in _orphans)
            _conn.execute(text(f"DELETE FROM work_entries WHERE report_id IN ({_ids})"))
            _conn.execute(text(f"DELETE FROM weekly_reports WHERE id IN ({_ids})"))
            _conn.commit()

    # ── Seed default work codes ───────────────────────────────────────────────
    _DEFAULT_WORK_CODES = [
        (1, "Jalkojen poraus/asennus"),
        (2, "Rungon asennus ja suoristus"),
        (3, "Villan asennus"),
        (4, "Kipsilevyjen asennus"),
    ]

    with Session(engine) as _db:
        for _code, _desc in _DEFAULT_WORK_CODES:
            if not _db.query(WorkCode).filter(
                WorkCode.code == _code, WorkCode.user_id == None
            ).first():
                _db.add(WorkCode(code=_code, description=_desc, user_id=None))
        _db.commit()

    # ── FastAPI app ───────────────────────────────────────────────────────────
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    from app.routers import auth, reports, work_codes, projects, stats

    _app = FastAPI(title="DoneGo API", version="1.0.0")
    _app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    _app.include_router(auth.router)
    _app.include_router(reports.router)
    _app.include_router(work_codes.router)
    _app.include_router(projects.router)
    _app.include_router(stats.router)

    @_app.get("/health", tags=["health"])
    def health():
        return {"status": "ok"}

    # ── Async WSGI bridge ─────────────────────────────────────────────────────
    # Passenger is WSGI (sync); FastAPI is ASGI (async).
    # A background thread runs a persistent asyncio event loop; each request
    # submits a coroutine to that loop and blocks until the result is ready.
    _ws = {"loop": None, "thread": None}
    _worker_lock = threading.Lock()

    def _get_loop():
        with _worker_lock:
            if _ws["loop"] is None or not _ws["loop"].is_running():
                _ws["loop"] = asyncio.new_event_loop()
                _ws["thread"] = threading.Thread(
                    target=_ws["loop"].run_forever, daemon=True, name="asgi-loop"
                )
                _ws["thread"].start()
                _log(f"asyncio event loop started (pid={os.getpid()})")
        return _ws["loop"]

    async def _asgi_call(environ):
        method      = environ["REQUEST_METHOD"]
        script_name = environ.get("SCRIPT_NAME", "")
        path_info   = environ.get("PATH_INFO", "/")
        # Passenger strips the mount prefix into SCRIPT_NAME; reconstruct full path
        path        = (script_name + path_info) or "/"
        query       = environ.get("QUERY_STRING", "").encode()
        body_size   = int(environ.get("CONTENT_LENGTH") or 0)
        body        = environ["wsgi.input"].read(body_size) if body_size else b""

        headers = [
            (k[5:].replace("_", "-").lower().encode(), v.encode())
            for k, v in environ.items() if k.startswith("HTTP_")
        ]
        if environ.get("CONTENT_TYPE"):
            headers.append((b"content-type", environ["CONTENT_TYPE"].encode()))
        if environ.get("CONTENT_LENGTH"):
            headers.append((b"content-length", environ["CONTENT_LENGTH"].encode()))

        scope = {
            "type":         "http",
            "asgi":         {"version": "3.0"},
            "http_version": "1.1",
            "method":       method,
            "scheme":       "https" if environ.get("HTTPS") == "on" or environ.get("HTTP_X_FORWARDED_PROTO") == "https" else "http",
            "path":         path,
            "query_string": query,
            "root_path":    "",
            "headers":      headers,
            "server":       (environ.get("SERVER_NAME", "localhost"), int(environ.get("SERVER_PORT", 80))),
            "client":       (environ.get("REMOTE_ADDR", "127.0.0.1"), int(environ.get("REMOTE_PORT") or 0)),
        }

        resp_status  = {}
        resp_headers = {}
        resp_body    = []

        async def receive():
            return {"type": "http.request", "body": body, "more_body": False}

        async def send(message):
            if message["type"] == "http.response.start":
                resp_status["code"]  = message["status"]
                resp_headers["list"] = [
                    (k.decode(), v.decode()) for k, v in message.get("headers", [])
                ]
            elif message["type"] == "http.response.body":
                resp_body.append(message.get("body", b""))

        await _app(scope, receive, send)
        return resp_status, resp_headers, resp_body

    def application(environ, start_response):
        try:
            loop   = _get_loop()
            future = asyncio.run_coroutine_threadsafe(_asgi_call(environ), loop)
            resp_status, resp_headers, resp_body = future.result(timeout=60)
            code = resp_status.get("code", 500)
            start_response(
                f"{code} {_HTTP_PHRASES.get(code, 'Unknown')}",
                resp_headers.get("list", []),
            )
            return resp_body
        except Exception:
            _tb = traceback.format_exc()
            method = environ.get("REQUEST_METHOD", "GET")
            path   = environ.get("SCRIPT_NAME", "") + environ.get("PATH_INFO", "/")
            with open(os.path.join(app_dir, "request_error.log"), "a", encoding="utf-8") as _ef:
                _ef.write(f"\n[{datetime.now().strftime('%H:%M:%S')}] {method} {path}\n{_tb}\n")
            start_response("500 Internal Server Error", [("Content-Type", "text/plain")])
            return [b"Internal Server Error"]

    _log("Startup complete - FastAPI application ready")

except Exception:
    _tb = traceback.format_exc()
    _log(f"STARTUP FAILED:\n{_tb}")
    with open(os.path.join(app_dir, "startup_error.log"), "w", encoding="utf-8") as _ef:
        _ef.write(_tb)
    raise
