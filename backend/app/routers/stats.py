from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.weekly_report import WeeklyReport
from app.models.work_entry import WorkEntry
from app.models.work_code import WorkCode
from app.models.project import Project
from app.models.user import User
from app.dependencies import get_current_user
from app.services.access import MANAGE, reportable_project_ids
from app.models.firm import OrgMember
from app.services.pricing import row_amount


def _my_projects(db: Session, user: User) -> list[Project]:
    """Own personal projects plus firm projects the user reports on.

    Prices of firm projects are hidden from workers: those projects are returned
    as detached copies with no prices, so earnings count only what the user may see.
    """
    ids = reportable_project_ids(db, user)
    q = db.query(Project).filter((Project.user_id == user.id) | (Project.id.in_(ids or [-1])))
    managed_orgs = {
        oid for (oid,) in db.query(OrgMember.org_id).filter(
            OrgMember.user_id == user.id, OrgMember.status == "active", OrgMember.role.in_(MANAGE)
        )
    }
    out = []
    for p in q.all():
        if p.org_id is not None and p.org_id not in managed_orgs and not p.show_prices:
            p = Project(id=p.id, name=p.name, project_code=p.project_code, org_id=p.org_id)
            p.prices_hidden = True  # price list amounts are not counted either
        out.append(p)
    return out

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/summary")
def get_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Overall totals: hours, area, report count by status."""
    reports = (
        db.query(WeeklyReport)
        .filter(WeeklyReport.user_id == current_user.id)
        .all()
    )
    projects_list = _my_projects(db, current_user)
    project_map = {p.id: p for p in projects_list}

    total_hours = 0.0
    total_area = 0.0
    total_earnings = 0.0
    status_counts = {"draft": 0, "saved": 0, "sent": 0}

    for report in reports:
        status_counts[report.status] = status_counts.get(report.status, 0) + 1
        if report.status in ("saved", "sent"):
            proj = project_map.get(report.project_id)
            counted = proj is not None and not getattr(proj, "prices_hidden", False)
            for entry in report.entries:
                try:
                    total_hours += float(entry.hours or 0)
                except (TypeError, ValueError):
                    pass
                try:
                    total_area += float(entry.area or 0)
                except (TypeError, ValueError):
                    pass
                if counted:
                    # Price list rows: their snapshot amount; old rows: hours and m² at the project's prices
                    total_earnings += row_amount(entry, proj)

    return {
        "total_hours": round(total_hours, 2),
        "total_area": round(total_area, 2),
        "total_earnings": round(total_earnings, 2),
        "report_count": len(reports),
        "project_count": len(projects_list),
        "status_counts": status_counts,
    }


@router.get("/by-week")
def get_by_week(
    year: int | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Hours and area totals grouped by year+week, optionally filtered by year."""
    filters = [
        WeeklyReport.user_id == current_user.id,
        WeeklyReport.status.in_(["saved", "sent"]),
    ]
    if year is not None:
        filters.append(WeeklyReport.year == year)
    reports = (
        db.query(WeeklyReport)
        .filter(*filters)
        .order_by(WeeklyReport.year.asc(), WeeklyReport.week_number.asc())
        .all()
    )

    week_map: dict[str, dict] = {}
    for report in reports:
        key = f"{report.year}-V{report.week_number:02d}"
        if key not in week_map:
            week_map[key] = {"label": key, "hours": 0.0, "area": 0.0}
        for entry in report.entries:
            try:
                week_map[key]["hours"] += float(entry.hours or 0)
            except (TypeError, ValueError):
                pass
            try:
                week_map[key]["area"] += float(entry.area or 0)
            except (TypeError, ValueError):
                pass

    result = [
        {**v, "hours": round(v["hours"], 2), "area": round(v["area"], 2)}
        for v in week_map.values()
    ]
    return result


@router.get("/by-project")
def get_by_project(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Hours grouped by project."""
    reports = (
        db.query(WeeklyReport)
        .filter(
            WeeklyReport.user_id == current_user.id,
            WeeklyReport.status.in_(["saved", "sent"]),
        )
        .all()
    )

    projects = {
        p.id: (f"{p.project_code} – {p.name}" if p.project_code else p.name)
        for p in _my_projects(db, current_user)
    }

    project_map: dict[str, float] = {}
    for report in reports:
        label = projects.get(report.project_id, "Ei projektia")
        if label not in project_map:
            project_map[label] = 0.0
        for entry in report.entries:
            try:
                project_map[label] += float(entry.hours or 0)
            except (TypeError, ValueError):
                pass

    return [
        {"label": k, "hours": round(v, 2)}
        for k, v in sorted(project_map.items(), key=lambda x: -x[1])
    ]


@router.get("/by-workcode")
def get_by_workcode(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Hours grouped by work code."""
    reports = (
        db.query(WeeklyReport)
        .filter(
            WeeklyReport.user_id == current_user.id,
            WeeklyReport.status.in_(["saved", "sent"]),
        )
        .all()
    )

    work_codes = {
        wc.code: f"{wc.code} – {wc.description}"
        for wc in db.query(WorkCode)
        .filter(WorkCode.user_id == current_user.id)
        .all()
    }

    code_map: dict[str, float] = {}
    for report in reports:
        for entry in report.entries:
            if entry.work_code is None:
                continue
            label = work_codes.get(entry.work_code, f"Koodi {entry.work_code}")
            if label not in code_map:
                code_map[label] = 0.0
            try:
                code_map[label] += float(entry.hours or 0)
            except (TypeError, ValueError):
                pass

    return [
        {"label": k, "hours": round(v, 2)}
        for k, v in sorted(code_map.items(), key=lambda x: -x[1])
    ]


# Finnish weekday abbreviation → offset from Monday (0=Mon … 6=Sun)
_DAY_OFFSETS = {"Ma": 0, "Ti": 1, "Ke": 2, "To": 3, "Pe": 4, "La": 5, "Su": 6}


@router.get("/by-day")
def get_by_day(
    year: int | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Hours and area totals grouped by calendar day (YYYY-MM-DD)."""
    filters = [
        WeeklyReport.user_id == current_user.id,
        WeeklyReport.status.in_(["saved", "sent"]),
    ]
    if year is not None:
        filters.append(WeeklyReport.year == year)

    reports = (
        db.query(WeeklyReport)
        .filter(*filters)
        .order_by(WeeklyReport.year.asc(), WeeklyReport.week_number.asc())
        .all()
    )

    day_map: dict[str, dict] = {}
    for report in reports:
        try:
            monday = date.fromisocalendar(report.year, report.week_number, 1)
        except (ValueError, AttributeError):
            continue
        for entry in report.entries:
            offset = _DAY_OFFSETS.get(entry.day, -1)
            if offset < 0:
                continue
            d = monday + timedelta(days=offset)
            key = d.isoformat()  # "2026-03-23"
            if key not in day_map:
                day_map[key] = {"label": key, "hours": 0.0, "area": 0.0}
            try:
                day_map[key]["hours"] += float(entry.hours or 0)
            except (TypeError, ValueError):
                pass
            try:
                day_map[key]["area"] += float(entry.area or 0)
            except (TypeError, ValueError):
                pass

    return sorted(
        [
            {**v, "hours": round(v["hours"], 2), "area": round(v["area"], 2)}
            for v in day_map.values()
        ],
        key=lambda x: x["label"],
    )
