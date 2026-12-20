"""ASGI entry point for NGINX Unit (DirectAdmin "fastapi" template: module=asgi, callable=app).

Self-restart after deploys: the pipeline touches restart.txt next to this file.
Each process remembers the file's timestamp when it started; once the file is
newer, the process finishes its in-flight requests and exits, and Unit starts
a fresh process with the new code on the next request. (Same idea as
Passenger's tmp/restart.txt.)
"""
import asyncio
import os
from pathlib import Path

from app.main import app as fastapi_app

RESTART_FILE = Path(__file__).resolve().parent / "restart.txt"


def _mtime() -> float:
    try:
        return RESTART_FILE.stat().st_mtime
    except FileNotFoundError:
        return 0.0


_started_with = _mtime()
_state = {"in_flight": 0, "exiting": False}


def _exit_soon() -> None:
    # Give Unit a moment to flush the last response, then end this process.
    asyncio.get_running_loop().call_later(0.5, os._exit, 0)


async def app(scope, receive, send):
    if scope["type"] != "http":
        return await fastapi_app(scope, receive, send)  # lifespan, websocket

    _state["in_flight"] += 1
    try:
        await fastapi_app(scope, receive, send)
    finally:
        _state["in_flight"] -= 1
        if not _state["exiting"] and _mtime() > _started_with:
            _state["exiting"] = True
        if _state["exiting"] and _state["in_flight"] == 0:
            _exit_soon()
