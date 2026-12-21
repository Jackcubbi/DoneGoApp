"""Profile images: upload/remove for the signed-in user, public read by random key."""
import secrets

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.avatar import Avatar
from app.models.user import User
from app.schemas.user import UserOut
from app.services.avatar import MAX_UPLOAD_BYTES, InvalidImage, make_avatar

router = APIRouter(prefix="/api", tags=["avatars"])


@router.put("/me/avatar", response_model=UserOut)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Image too large")
    try:
        data = make_avatar(raw)
    except InvalidImage:
        raise HTTPException(status_code=400, detail="Not a supported image")

    avatar = db.get(Avatar, current_user.id)
    if avatar is None:
        db.add(Avatar(user_id=current_user.id, data=data))
    else:
        avatar.data = data
    current_user.avatar_key = secrets.token_urlsafe(16)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.delete("/me/avatar", response_model=UserOut)
def remove_avatar(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(Avatar).filter(Avatar.user_id == current_user.id).delete()
    current_user.avatar_key = None
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/avatars/{key}.webp")
def get_avatar(key: str, db: Session = Depends(get_db)):
    """Public so <img> tags work without a token; the key is random and unguessable."""
    user = db.query(User).filter(User.avatar_key == key).first()
    avatar = db.get(Avatar, user.id) if user else None
    if avatar is None:
        raise HTTPException(status_code=404, detail="Not found")
    return Response(
        content=avatar.data,
        media_type="image/webp",
        # The key changes on every upload, so the image never changes at a URL
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )
