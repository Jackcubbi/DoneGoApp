"""Which columns a report uses: hours, overtime and/or item.

Stored with the report as a comma list ("hours,item"). Reports saved before the
switches existed (NULL) use hours and item, plus overtime when a row has it.
"""
from __future__ import annotations

COLUMNS = ("hours", "overtime", "item")
DEFAULT = ["hours", "item"]


def clean_columns(values) -> list[str]:
    """Known names in a fixed order; overtime needs hours; hours or item stays on."""
    chosen = {str(v).strip() for v in (values or [])} - {""}
    if chosen - set(COLUMNS):
        raise ValueError("unknown column")
    out = [c for c in COLUMNS if c in chosen]
    if "hours" not in out and "overtime" in out:
        out.remove("overtime")
    if "hours" not in out and "item" not in out:
        raise ValueError("a report needs hours or items")
    return out


def resolve_columns(stored: str | None, entries=()) -> list[str]:
    if stored:
        try:
            return clean_columns(stored.split(","))
        except ValueError:
            pass
    cols = list(DEFAULT)
    if any(getattr(e, "overtime", None) for e in entries):
        cols.insert(1, "overtime")
    return cols
