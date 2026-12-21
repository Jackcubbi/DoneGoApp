from pydantic import BaseModel, EmailStr, Field

from app.schemas.user import UserRole


class RegisterRequest(BaseModel):
    name: str
    surname: str
    email: EmailStr
    phone: str | None = None
    password: str
    role: UserRole
    join_org_id: int | None = None  # optional join request sent with the sign-up (worker roles)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PasswordResetRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=6)
