from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.project import Project
from app.models.weekly_report import WeeklyReport
from app.models.work_entry import WorkEntry
from app.models.work_code import WorkCode
from app.models.time_entry import TimeEntry
from app.models.user import User
from app.schemas.report import ReportCreate, ReportUpdate, ReportOut
from app.dependencies import get_current_user, get_download_user
from app.services.pdf import generate_report_pdf
from app.services.whatsapp import send_whatsapp_report
from app.services.translation import translate_to_finnish
from app.services import app_settings
from app.services.access import can_manage_project, can_report_on, require_active_firm
from app.services.accounts import utcnow
from app.services.notify import manager_ids, notify
from app.models.firm import Organization
from app.services.report_columns import resolve_columns
from app.services.pricing import (apply_prices, effective_items, overtime_factor, parse_quantity, priced_fields,
                                  prices_visible, rated_project)

router = APIRouter(prefix="/api/reports", tags=["reports"])


_SNAPSHOT = ("price_item_id", "base_item_id", "item_name", "item_kind", "item_unit", "unit_price", "amount", "item_part")


def _snapshots(report: WeeklyReport) -> dict[int, dict]:
    """The report's saved item rows by item id, before an update replaces them."""
    out: dict[int, dict] = {}
    for e in report.entries:
        if e.price_item_id is not None and e.price_item_id not in out:
            out[e.price_item_id] = {k: getattr(e, k) for k in _SNAPSHOT} | {"quantity": e.quantity, "hours": e.hours}
    return out


def _from_snapshot(entry, snap: dict) -> dict:
    """Keep a row's saved item when the item is no longer in the author's list (the
    worker was moved to another list, or the item was removed): the saved unit price
    stays, the amount follows the row's new quantity or hours."""
    out = {k: snap[k] for k in _SNAPSHOT} | {"quantity": entry.quantity}
    price, kind = snap["unit_price"], snap["item_kind"]
    try:
        if price is None:
            out["amount"] = None
        elif kind == "hourly":
            out["quantity"] = None
            h = float(entry.hours) if entry.hours else 0.0
            out["amount"] = round(h * price * overtime_factor(entry), 2) if h else None
        elif kind == "pct":
            # base price × % is fixed by the saved row: scale its amount by the quantity
            old_q, new_q = parse_quantity(snap["quantity"]), parse_quantity(entry.quantity)
            out["amount"] = (round(snap["amount"] * new_q / old_q, 2)
                             if snap["amount"] is not None and old_q and new_q is not None else None)
            out["base_item_id"] = snap["base_item_id"]
        else:
            q = parse_quantity(entry.quantity)
            out["amount"] = round(q * price, 2) if q is not None else None
    except (TypeError, ValueError):
        out["amount"] = None
    return out


def _write_entries(db: Session, report: WeeklyReport, entries, previous: dict[int, dict] | None = None) -> None:
    """Add the rows; a row naming a price list item gets its snapshot and amount.

    Items are checked against the author's own list (their group list with their own
    prices): an item of another list is ignored, unless the row already had it.
    """
    project = rated_project(db, db.get(Project, report.project_id) if report.project_id else None, report.user_id)
    items = effective_items(db, project, report.user_id)
    previous = previous or {}
    # A row keeps its timer mark only for the author's own timer runs
    marks = {e.time_entry_id for e in entries if e.time_entry_id}
    own_runs = ({tid for (tid,) in db.query(TimeEntry.id).filter(TimeEntry.id.in_(marks),
                                                                  TimeEntry.user_id == report.user_id)}
                if marks else set())
    # Saved switches; a report without them (an older client) keeps what it sends
    cols = resolve_columns(report.columns, entries)
    for e in entries:
        # A switched-off column keeps nothing: what the form hides is not counted either
        drop = {}
        if "hours" not in cols:
            drop |= {"hours": None, "overtime": None}
        elif "overtime" not in cols:
            drop["overtime"] = None
        if "item" not in cols:
            drop |= {"price_item_id": None, "base_item_id": None, "quantity": None,
                     "work_code": None, "description": None}
        if drop:
            e = e.model_copy(update=drop)
        if "hours" not in cols and e.price_item_id is not None:
            kind = (items[e.price_item_id].kind if e.price_item_id in items
                    else (previous.get(e.price_item_id) or {}).get("item_kind"))
            if kind == "hourly":
                raise HTTPException(status_code=422, detail="An hourly item needs the hours column")
        if e.price_item_id is not None and e.price_item_id not in items and e.price_item_id in previous:
            priced = _from_snapshot(e, previous[e.price_item_id])
        else:
            priced = priced_fields(e, project, items)
        db.add(WorkEntry(
            report_id=report.id, day=e.day, hours=e.hours,
            area=e.area, objects=e.objects,
            description=e.description, work_code=e.work_code,
            overtime=e.overtime if e.hours else None,  # a premium needs hours
            time_entry_id=e.time_entry_id if e.time_entry_id in own_runs else None,
            **priced,
        ))


def _out(db: Session, user: User, report: WeeklyReport) -> dict:
    """The report as its author may see it: prices hidden when the firm hides them."""
    data = ReportOut.model_validate(report).model_dump()
    project = db.get(Project, report.project_id) if report.project_id else None
    visible = prices_visible(db, user, project)
    return apply_prices(data, report, rated_project(db, project, report.user_id), visible)


def _get_own_report(report_id: int, db: Session, user: User) -> WeeklyReport:
    report = (
        db.query(WeeklyReport)
        .filter(WeeklyReport.id == report_id, WeeklyReport.user_id == user.id)
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


def _ensure_own_project(project_id: int, db: Session, user: User) -> Project:
    """The user's own project, or a firm project they report on."""
    project = db.get(Project, project_id)
    _ensure_firm_active(db, project)
    if not can_report_on(db, user, project):
        raise HTTPException(status_code=404, detail="Project not found")
    return project


LOCKED = ("submitted", "approved")


def _ensure_firm_active(db: Session, project: Project | None) -> None:
    """No new work for a paused firm (its owner left the Yritys/Toiminimi role)."""
    if project is not None and project.org_id is not None:
        org = db.get(Organization, project.org_id)
        if org is not None:
            require_active_firm(db, org)


def _ensure_editable(report: WeeklyReport) -> None:
    if report.review_status in LOCKED:
        raise HTTPException(status_code=409, detail="Report is locked")


def _translate_entries(db: Session, entries) -> None:
    """Translate entry.objects to Finnish, caching in objects_fi. Commits if any row updated."""
    if not app_settings.get(db, "deepl_enabled"):
        return
    dirty = False
    for entry in entries:
        if entry.objects and not entry.objects_fi:
            fi = translate_to_finnish(entry.objects)
            if fi:
                entry.objects_fi = fi
                dirty = True
    if dirty:
        db.commit()


def _get_wc_map(db: Session, user_id: int) -> dict[int, str]:
    codes = (
        db.query(WorkCode)
        .filter(WorkCode.user_id == user_id)
        .all()
    )
    result: dict[int, str] = {}
    dirty = False
    translate = app_settings.get(db, "deepl_enabled")
    for wc in codes:
        # Use the cached Finnish translation; translate + cache on first use
        if wc.description_fi:
            result[wc.code] = wc.description_fi
        else:
            fi = translate_to_finnish(wc.description) if translate else None
            if fi:
                wc.description_fi = fi
                dirty = True
            result[wc.code] = fi or wc.description
    if dirty:
        db.commit()
    return result


@router.get("", response_model=list[ReportOut])
def list_reports(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(WeeklyReport)
        .filter(WeeklyReport.user_id == current_user.id)
        .order_by(WeeklyReport.year.desc(), WeeklyReport.week_number.desc(), WeeklyReport.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [_out(db, current_user, r) for r in rows]


@router.post("", response_model=ReportOut, status_code=201)
def create_report(
    payload: ReportCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _ensure_own_project(payload.project_id, db, current_user)
    report = WeeklyReport(
        user_id=current_user.id,
        project_id=payload.project_id,
        week_number=payload.week_number,
        year=payload.year,
        status=payload.status,
        columns=",".join(payload.columns) if payload.columns else None,
    )
    db.add(report)
    db.flush()
    _write_entries(db, report, payload.entries)
    db.commit()
    db.refresh(report)
    return _out(db, current_user, report)


@router.get("/{report_id}", response_model=ReportOut)
def get_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return _out(db, current_user, _get_own_report(report_id, db, current_user))


@router.put("/{report_id}", response_model=ReportOut)
def update_report(
    report_id: int,
    payload: ReportUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = _get_own_report(report_id, db, current_user)
    _ensure_editable(report)
    _ensure_firm_active(db, db.get(Project, report.project_id) if report.project_id else None)
    old_project_id = report.project_id
    if payload.week_number is not None:
        report.week_number = payload.week_number
    if payload.year is not None:
        report.year = payload.year
    if payload.project_id is not None and payload.project_id != report.project_id:
        if report.review_status is not None:
            raise HTTPException(status_code=409, detail="Report is locked")
        _ensure_own_project(payload.project_id, db, current_user)
        report.project_id = payload.project_id
    if payload.columns is not None:
        report.columns = ",".join(payload.columns)
    if payload.entries is not None:
        # Saved item rows are kept only within the same project
        previous = _snapshots(report) if report.project_id == old_project_id else {}
        for entry in list(report.entries):
            db.delete(entry)
        db.flush()
        _write_entries(db, report, payload.entries, previous)
    report.status = "saved"
    db.commit()
    db.refresh(report)
    return _out(db, current_user, report)


@router.get("/{report_id}/pdf")
def download_pdf(
    report_id: int,
    prices: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_download_user),
):
    report = _get_own_report(report_id, db, current_user)
    wc_map = _get_wc_map(db, current_user.id)
    _translate_entries(db, report.entries)
    project = db.get(Project, report.project_id) if report.project_id else None
    # `prices=false` makes a copy without prices; asking for prices never grants them
    show = prices and prices_visible(db, current_user, project)
    pdf_bytes = generate_report_pdf(report, wc_map, current_user, show_prices=show,
                                    project=rated_project(db, project, report.user_id))
    filename = f"report_week{report.week_number}_{report.year}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/{report_id}/send")
def send_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = _get_own_report(report_id, db, current_user)
    wc_map = _get_wc_map(db, current_user.id)
    _translate_entries(db, report.entries)
    project = db.get(Project, report.project_id) if report.project_id else None
    pdf_bytes = generate_report_pdf(report, wc_map, current_user,
                                    show_prices=prices_visible(db, current_user, project),
                                    project=rated_project(db, project, report.user_id))
    filename = f"report_week{report.week_number}_{report.year}.pdf"
    message = (
        f"📋 Viikkoraportti\n"
        f"Työntekijä: {current_user.name} {current_user.surname}\n"
        f"Viikko: {report.week_number} / {report.year}\n"
        f"PDF ladattavissa sovelluksesta: {filename}"
    )
    try:
        send_whatsapp_report(pdf_bytes, filename, message)
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    report.status = "sent"
    db.commit()
    return {"detail": "Raportti lähetetty onnistuneesti."}


@router.delete("/{report_id}", status_code=204)
def delete_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = _get_own_report(report_id, db, current_user)
    if report.review_status in LOCKED or report.contractor_status is not None:
        raise HTTPException(status_code=409, detail="Report is locked")
    db.delete(report)
    db.commit()


@router.post("/{report_id}/submit", response_model=ReportOut)
def submit_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Send a week on a firm project to the firm for approval. The firm's owner or admin
    approves their own week at once: nobody above them in the firm reviews it."""
    report = _get_own_report(report_id, db, current_user)
    project = db.get(Project, report.project_id) if report.project_id else None
    if not project or project.org_id is None:
        raise HTTPException(status_code=400, detail="Not a firm project")
    _ensure_firm_active(db, project)
    if not can_report_on(db, current_user, project):
        raise HTTPException(status_code=404, detail="Project not found")
    _ensure_editable(report)
    if not report.entries:
        raise HTTPException(status_code=400, detail="Report is empty")
    report.submitted_at = utcnow()
    report.worker_name = f"{current_user.name} {current_user.surname}".strip()
    if report.status == "draft":
        report.status = "saved"
    if can_manage_project(db, current_user, project):
        report.review_status, report.reviewed_by, report.reviewed_at = "approved", current_user.id, utcnow()
        report.review_comment = None
        db.commit()
        db.refresh(report)
        return _out(db, current_user, report)
    report.review_status = "submitted"
    org = db.get(Organization, project.org_id)
    notify(
        db, manager_ids(db, org.id, exclude=current_user.id), "report_submitted",
        org_id=org.id, org=org.name, report_id=report.id, user=report.worker_name,
        project=project.name, week=report.week_number, year=report.year,
    )
    db.commit()
    db.refresh(report)
    return _out(db, current_user, report)
