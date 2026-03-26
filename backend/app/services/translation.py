import httpx

from app.config import settings


def translate_to_finnish(text: str) -> str | None:
    """Translate *text* to Finnish via the DeepL API.

    Returns the translated string, or ``None`` if:
    - ``DEEPL_API_KEY`` is not configured in settings, or
    - the API call fails for any reason (network error, quota exceeded, etc.)

    Free-tier DeepL API keys end with ``:fx`` and use a different base URL.
    """
    if not settings.DEEPL_API_KEY or not text.strip():
        return None

    base = "api-free" if settings.DEEPL_API_KEY.endswith(":fx") else "api"
    url = f"https://{base}.deepl.com/v2/translate"

    try:
        resp = httpx.post(
            url,
            headers={"Authorization": f"DeepL-Auth-Key {settings.DEEPL_API_KEY}"},
            json={"text": [text], "target_lang": "FI"},
            timeout=5.0,
        )
        resp.raise_for_status()
        return resp.json()["translations"][0]["text"]
    except Exception:
        return None
