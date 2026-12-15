from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # Set the real value in .env (never here): Neon URL in production,
    # e.g. postgresql://user:pass@ep-xxx-pooler....neon.tech/donegoapp?sslmode=require
    DATABASE_URL: str = "sqlite:///./donego.db"

    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost", "https://donego.rostsin.com"]

    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_WHATSAPP_FROM: str = ""
    WHATSAPP_GROUP_TO: str = ""

    # DeepL API key for translating custom work codes to Finnish in PDFs.
    # Free-tier keys end with ":fx".  Leave empty to skip translation.
    DEEPL_API_KEY: str = ""

    model_config = {"env_file": ".env"}


settings = Settings()
