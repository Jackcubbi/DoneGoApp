"""Download tickets: let the browser download a PDF straight from the user's click.

A fetch() + blob download starts the file only after the PDF is made, and a browser
then asks for "permission to download" (the click no longer counts). With a ticket the
link itself is the download: `/api/reports/7/pdf?ticket=…`.

A ticket names one user and one path, lives 2 minutes, and is signed with its own key,
so it can never be used as a login token (and a login token is never a ticket).
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

from app.config import settings

TICKET_SECONDS = 120
# Only the PDF downloads (and a firm's report ZIP) can be opened with a ticket
DOWNLOAD_PATH = re.compile(r"^/api/(reports/\d+/pdf|firms/\d+/(reports|incoming)/\d+/pdf|firms/\d+/reports/archive)$")


def _key() -> str:
    return settings.SECRET_KEY + "|download-ticket"


def make_ticket(user_id: int, path: str) -> str:
    if not DOWNLOAD_PATH.match(path):
        raise ValueError("not a download path")
    exp = datetime.now(timezone.utc) + timedelta(seconds=TICKET_SECONDS)
    return jwt.encode({"u": user_id, "p": path, "exp": exp}, _key(), algorithm=settings.ALGORITHM)


def ticket_user_id(ticket: str, path: str) -> int | None:
    """The ticket's user when it is valid for this exact path, else None."""
    try:
        data = jwt.decode(ticket, _key(), algorithms=[settings.ALGORITHM])
    except JWTError:
        return None
    if data.get("p") != path or not DOWNLOAD_PATH.match(path):
        return None
    uid = data.get("u")
    return uid if isinstance(uid, int) else None
