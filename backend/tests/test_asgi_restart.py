"""Tests for asgi.py: the NGINX Unit entry point and its self-restart after deploys."""
import asyncio
import os
import time


def _call(asgi_app, path="/health"):
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "GET",
             "scheme": "http", "path": path, "raw_path": path.encode(), "query_string": b"",
             "root_path": "", "headers": [], "server": ("t", 80), "client": ("c", 1)}
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    async def run():
        await asgi_app(scope, receive, send)
        await asyncio.sleep(0.6)  # let a scheduled exit fire

    asyncio.run(run())
    return sent[0]["status"]


def test_asgi_serves_the_fastapi_app():
    import asgi

    assert _call(asgi.app, "/health") == 200


def test_asgi_restarts_only_after_restart_file_changes(tmp_path, monkeypatch):
    import asgi

    exits = []
    monkeypatch.setattr(asgi.os, "_exit", lambda code: exits.append(code))
    marker = tmp_path / "restart.txt"
    marker.write_text("1")
    monkeypatch.setattr(asgi, "RESTART_FILE", marker)
    monkeypatch.setattr(asgi, "_started_with", marker.stat().st_mtime)
    monkeypatch.setattr(asgi, "_state", {"in_flight": 0, "exiting": False})

    assert _call(asgi.app) == 200
    assert exits == []  # unchanged marker: keep running

    marker.write_text("2")
    os.utime(marker, (time.time() + 5, time.time() + 5))  # clearly newer

    assert _call(asgi.app) == 200  # the request is still answered
    assert exits == [0]  # ...then the process exits so Unit loads new code
