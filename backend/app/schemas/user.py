import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, computed_field, field_validator

# Who the user is: picked at registration, changeable in Settings.
UserRole = Literal["company", "self_employed", "light_entrepreneur", "freelancer", "employee"]

BUSINESS_FIELDS = (
    "company_name", "business_id", "vat_id", "address", "iban", "employer", "invoicing_service",
)


class UserOut(BaseModel):
    id: int
    name: str
    surname: str
    email: EmailStr
    phone: str | None
    role: UserRole | None = None
    company_name: str | None = None
    business_id: str | None = None
    vat_id: str | None = None
    address: str | None = None
    iban: str | None = None
    employer: str | None = None
    invoicing_service: str | None = None
    avatar_key: str | None = Field(default=None, exclude=True)
    is_admin: bool = False
    discoverable: bool = True
    created_at: datetime

    model_config = {"from_attributes": True}

    @computed_field
    @property
    def avatar_url(self) -> str | None:
        return f"/api/avatars/{self.avatar_key}.webp" if self.avatar_key else None


def valid_business_id(value: str) -> bool:
    """Finnish Y-tunnus: 7 digits, hyphen, check digit (weights 7,9,10,5,8,4,2; mod 11)."""
    m = re.fullmatch(r"(\d{7})-(\d)", value)
    if not m:
        return False
    rem = sum(int(d) * w for d, w in zip(m.group(1), (7, 9, 10, 5, 8, 4, 2))) % 11
    if rem == 1:
        return False
    return int(m.group(2)) == (0 if rem == 0 else 11 - rem)


def valid_iban(value: str) -> bool:
    """ISO 13616 mod-97 check on an already normalised (no spaces, upper case) IBAN."""
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", value):
        return False
    moved = value[4:] + value[:4]
    return int("".join(str(int(c, 36)) for c in moved)) % 97 == 1


class UserUpdate(BaseModel):
    """Partial update: only the fields sent are changed."""
    name: str | None = None
    surname: str | None = None
    phone: str | None = None
    role: UserRole | None = None
    company_name: str | None = None
    business_id: str | None = None
    vat_id: str | None = None
    address: str | None = None
    iban: str | None = None
    employer: str | None = None
    invoicing_service: str | None = None
    discoverable: bool | None = None

    @field_validator("*", mode="before")
    @classmethod
    def _strip(cls, v):
        if isinstance(v, str):
            v = v.strip()
            return v or None
        return v

    @field_validator("name", "surname")
    @classmethod
    def _not_blank(cls, v):
        if v is None:
            raise ValueError("must not be empty")
        return v

    @field_validator("business_id")
    @classmethod
    def _business_id(cls, v):
        if v is not None and not valid_business_id(v):
            raise ValueError("invalid Y-tunnus")
        return v

    @field_validator("iban", mode="before")
    @classmethod
    def _iban(cls, v):
        if isinstance(v, str):
            v = re.sub(r"\s+", "", v).upper() or None
            if v is not None and not valid_iban(v):
                raise ValueError("invalid IBAN")
        return v


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=6)


class EmailChange(BaseModel):
    password: str
    new_email: EmailStr


class AccountDelete(BaseModel):
    password: str


class RoleChange(BaseModel):
    """Changing an existing role is confirmed with the password."""
    role: UserRole
    password: str
    # Required for Yritys/Toiminimi: the user accepts acting with a business's responsibility
    accept_liability: bool = False


class AdminUserRow(BaseModel):
    """A user as the admin sees them: account data and counts, never report contents."""
    id: int
    name: str
    surname: str
    email: EmailStr
    phone: str | None = None
    role: UserRole | None = None
    is_admin: bool
    is_protected_admin: bool
    is_blocked: bool
    has_photo: bool = False
    created_at: datetime | None = None
    last_login_at: datetime | None = None
    project_count: int = 0
    report_count: int = 0

    model_config = {"from_attributes": True}


class AdminUserDetail(AdminUserRow):
    company_name: str | None = None
    business_id: str | None = None
    vat_id: str | None = None
    address: str | None = None
    iban: str | None = None
    employer: str | None = None
    invoicing_service: str | None = None
    avatar_url: str | None = None
    audit: list[dict] = []


class AdminFlag(BaseModel):
    is_admin: bool


class Announcement(BaseModel):
    text: str = Field(default="", max_length=500)
    level: Literal["info", "warning"] = "info"
    active: bool = False


class AppSettingsUpdate(BaseModel):
    registration_open: bool | None = None
    announcement: Announcement | None = None
    deepl_enabled: bool | None = None
    time_tracking_enabled: bool | None = None
