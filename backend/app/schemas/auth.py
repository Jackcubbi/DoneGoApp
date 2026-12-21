from pydantic import BaseModel, EmailStr

from app.schemas.user import UserRole


class RegisterRequest(BaseModel):
    name: str
    surname: str
    email: EmailStr
    phone: str | None = None
    password: str
    role: UserRole


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
