"""Work hours: stored as a decimal string with a dot ("7.5"), shown as "7 t 30 min"."""
import re

MAX_HOURS = 24


def parse_hours(value) -> float | None:
    """'7.5', '7,5', '7:30' or 7.5 -> 7.5. Empty -> None. Raises ValueError for anything else."""
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    m = re.fullmatch(r"(\d{1,2}):([0-5]\d)", s)
    if m:
        return int(m.group(1)) + int(m.group(2)) / 60
    return float(s.replace(",", "."))


def normalize_hours(value) -> str | None:
    """The stored form: a plain decimal with a dot, at most 4 decimals ('0.25', '7.5', '8')."""
    h = parse_hours(value)
    if h is None:
        return None
    if not 0 <= h <= MAX_HOURS:
        raise ValueError(f"hours must be between 0 and {MAX_HOURS}")
    return f"{round(h, 4):g}"


def format_hm(hours: float) -> str:
    """For the Finnish PDF: 7.5 -> '7 t 30 min', 8 -> '8 t', 0.25 -> '15 min', 0 -> '0 t'."""
    total = round((hours or 0) * 60)
    h, m = divmod(total, 60)
    if h and m:
        return f"{h} t {m} min"
    return f"{m} min" if m else f"{h} t"
