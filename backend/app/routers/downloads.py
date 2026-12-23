"""Download tickets for PDF links (see services/download.py)."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.dependencies import get_current_user
from app.models.user import User
from app.services.download import TICKET_SECONDS, make_ticket

router = APIRouter(prefix="/api/downloads", tags=["downloads"])


class TicketIn(BaseModel):
    path: str = Field(max_length=200)  # e.g. /api/reports/7/pdf


@router.post("/ticket")
def download_ticket(payload: TicketIn, user: User = Depends(get_current_user)):
    """A 2-minute ticket for one PDF path. The PDF endpoint still checks access."""
    try:
        ticket = make_ticket(user.id, payload.path)
    except ValueError:
        raise HTTPException(status_code=400, detail="Not a download")
    return {"ticket": ticket, "expires_in": TICKET_SECONDS}
