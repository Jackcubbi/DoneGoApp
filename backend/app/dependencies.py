from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from jose import JWTError, jwt

from app.config import settings
from app.database import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/login")
optional_oauth2 = OAuth2PasswordBearer(tokenUrl="/api/login", auto_error=False)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id: int | None = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    return _active_user(db, int(user_id), credentials_exception)


def _active_user(db: Session, user_id: int, not_found: HTTPException):
    from app.models.user import User  # local import to avoid circular deps

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise not_found
    if user.is_blocked:
        # Stops sessions that were open when the account was blocked
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account blocked")
    return user


def get_download_user(
    request: Request,
    ticket: str | None = None,
    token: str | None = Depends(optional_oauth2),
    db: Session = Depends(get_db),
):
    """PDF downloads: the usual login, or a download ticket for this exact path."""
    if token:
        return get_current_user(token, db)
    from app.services.download import ticket_user_id

    uid = ticket_user_id(ticket, request.url.path) if ticket else None
    if uid is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate credentials")
    return _active_user(db, uid, HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                                               detail="Could not validate credentials"))


def get_admin_user(user=Depends(get_current_user)):
    if not user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")
    return user
