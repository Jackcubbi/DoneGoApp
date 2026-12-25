from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/.env, found the same way whatever folder the app or a script runs from.
# Real environment variables always win over this file.
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",  # an unknown line in .env must not stop the app
    )

    # Generate: python -c "import secrets; print(secrets.token_hex(32))"
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # Set the real value in .env (never here): Neon URL in production,
    # e.g. postgresql://user:pass@ep-xxx-pooler....neon.tech/donegoapp?sslmode=require
    DATABASE_URL: str = "sqlite:///./donego.db"

    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://localhost",
        "https://donego.app",
        "https://donego.rostsin.com",
    ]

    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_WHATSAPP_FROM: str = ""
    WHATSAPP_GROUP_TO: str = ""

    # DeepL API key for translating custom work codes to Finnish in PDFs.
    # Free-tier keys end with ":fx".  Leave empty to skip translation.
    DEEPL_API_KEY: str = ""

    # Web Push (phone reminders of the timer). Keys only in .env, never in code:
    # python -m app.jobs.vapid_keys prints a new pair to paste there.
    VAPID_PUBLIC_KEY: str = ""
    VAPID_PRIVATE_KEY: str = ""
    VAPID_SUBJECT: str = "https://donego.app"

    # Platform admins, comma-separated: ADMIN_EMAILS=you@example.com,other@example.com
    ADMIN_EMAILS: str = ""

    @property
    def admin_emails(self) -> set[str]:
        return {e.strip().lower() for e in self.ADMIN_EMAILS.split(",") if e.strip()}

    @field_validator("SECRET_KEY")
    @classmethod
    def _strong_secret(cls, v: str) -> str:
        v = v.strip()
        if v.startswith("replace") or len(v) < 32:
            raise ValueError(
                "SECRET_KEY is missing, the example placeholder, or shorter than 32 characters. "
                'Generate one: python -c "import secrets; print(secrets.token_hex(32))"'
            )
        return v

    @field_validator("DATABASE_URL")
    @classmethod
    def _trim_url(cls, v: str) -> str:
        return v.strip()  # a stray space or newline pasted into .env breaks the URL


settings = Settings()
