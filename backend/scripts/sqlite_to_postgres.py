"""One-off copy of the DoneGo SQLite database into Postgres (Neon).

Usage (from the backend/ folder):
    python scripts/sqlite_to_postgres.py path/to/donego.db "postgresql://...neon.tech/donego?sslmode=require"

Keeps every id. Cleans rows that point at deleted parents (Postgres enforces
foreign keys, SQLite here did not). Refuses to write into a non-empty target
unless --force is given, which empties the DoneGo tables in the target first.
"""
import argparse
import os
import sys

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("sqlite_path", help="path to the source SQLite file")
parser.add_argument("target_url", help="Postgres connection string (Neon URL as-is)")
parser.add_argument("--force", action="store_true", help="empty the target tables first")
args = parser.parse_args()

if not os.path.isfile(args.sqlite_path):
    sys.exit(f"SQLite file not found: {args.sqlite_path}")

# app.* reads settings at import time: point it at the target before importing.
os.environ["DATABASE_URL"] = args.target_url
os.environ.setdefault("SECRET_KEY", "migration-script-only-never-used-for-tokens")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import MetaData, create_engine, func, select, text  # noqa: E402

from app.bootstrap import init_db  # noqa: E402
from app.database import Base, engine as target  # noqa: E402

if target.dialect.name != "postgresql":
    sys.exit("Target must be a Postgres URL.")

ORDER = ["users", "projects", "work_codes", "weekly_reports", "work_entries"]

source = create_engine(f"sqlite:///{os.path.abspath(args.sqlite_path)}")
src_meta = MetaData()
src_meta.reflect(bind=source)
missing = [t for t in ORDER if t not in src_meta.tables]
if missing:
    sys.exit(f"Source is missing tables: {missing}")

Base.metadata.create_all(bind=target)

with target.connect() as conn:
    non_empty = {
        t: conn.execute(select(func.count()).select_from(Base.metadata.tables[t])).scalar()
        for t in ORDER
    }
non_empty = {t: n for t, n in non_empty.items() if n}
if non_empty and not args.force:
    sys.exit(f"Target already has data {non_empty}; re-run with --force to replace it.")


def read(table: str) -> list[dict]:
    """Rows of a source table, limited to columns the target also has."""
    tgt_cols = set(Base.metadata.tables[table].columns.keys())
    src_table = src_meta.tables[table]
    cols = [c for c in src_table.columns if c.name in tgt_cols]
    with source.connect() as conn:
        return [dict(r._mapping) for r in conn.execute(select(*cols))]


rows = {t: read(t) for t in ORDER}
src_counts = {t: len(r) for t, r in rows.items()}
notes: list[str] = []

# ── clean rows whose parents are gone ────────────────────────────────────────
user_ids = {u["id"] for u in rows["users"]}

kept = [p for p in rows["projects"] if p["user_id"] in user_ids]
if len(kept) != len(rows["projects"]):
    notes.append(f"projects without user skipped: {len(rows['projects']) - len(kept)}")
rows["projects"] = kept
project_ids = {p["id"] for p in kept}

kept = [w for w in rows["work_codes"] if w["user_id"] is None or w["user_id"] in user_ids]
if len(kept) != len(rows["work_codes"]):
    notes.append(f"work codes without user skipped: {len(rows['work_codes']) - len(kept)}")
rows["work_codes"] = kept

kept, unlinked = [], 0
for r in rows["weekly_reports"]:
    if r["user_id"] not in user_ids:
        continue
    if r.get("project_id") is not None and r["project_id"] not in project_ids:
        r["project_id"] = None
        unlinked += 1
    kept.append(r)
if len(kept) != len(rows["weekly_reports"]):
    notes.append(f"reports without user skipped: {len(rows['weekly_reports']) - len(kept)}")
if unlinked:
    notes.append(f"reports whose project was deleted (kept, project cleared): {unlinked}")
rows["weekly_reports"] = kept
report_ids = {r["id"] for r in kept}

kept = [e for e in rows["work_entries"] if e["report_id"] in report_ids]
if len(kept) != len(rows["work_entries"]):
    notes.append(f"entries without report skipped: {len(rows['work_entries']) - len(kept)}")
rows["work_entries"] = kept

# ── copy in one transaction, then reset id counters ──────────────────────────
with target.begin() as conn:
    if args.force:
        conn.execute(text("TRUNCATE " + ", ".join(ORDER) + " RESTART IDENTITY CASCADE"))
    for t in ORDER:
        if rows[t]:
            conn.execute(Base.metadata.tables[t].insert(), rows[t])
    for t in ORDER:
        conn.execute(text(
            f"SELECT setval(pg_get_serial_sequence('{t}', 'id'), "
            f"COALESCE((SELECT MAX(id) FROM {t}), 1), "
            f"(SELECT MAX(id) FROM {t}) IS NOT NULL)"
        ))

init_db()  # adds any system work codes the source lacked; no-op otherwise

with target.connect() as conn:
    tgt_counts = {
        t: conn.execute(select(func.count()).select_from(Base.metadata.tables[t])).scalar()
        for t in ORDER
    }

print(f"{'table':<16}{'source':>8}{'target':>8}")
for t in ORDER:
    print(f"{t:<16}{src_counts[t]:>8}{tgt_counts[t]:>8}")
for n in notes:
    print("note:", n)
print("Done.")
