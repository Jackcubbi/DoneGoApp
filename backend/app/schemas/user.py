from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr

# Who the user is: picked at registration, changeable in the profile.
UserRole = Literal["company", "self_employed", "light_entrepreneur", "freelancer", "employee"]


class UserOut(BaseModel):
    id: int
    name: str
    surname: str
    email: EmailStr
    phone: str | None
    role: UserRole | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    role: UserRole
