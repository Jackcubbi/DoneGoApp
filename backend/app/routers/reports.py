from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.project import Project
from app.models.weekly_report import WeeklyReport
from app.models.work_entry import WorkEntry
from app.models.work_code import WorkCode
from app.models.user import User
from app.schemas.report import ReportCreate, ReportUpdate, ReportOut
from app.dependencies import get_current_user, get_download_user
from app.services.pdf import generate_report_pdf
from app.services.whatsapp import send_whatsapp_report
from app.services.translation import translate_to_finnish
from app.services import app_settings
from app.services.access import can_report_on, require_active_firm
from app.services.accounts import utcnow
from app.services.notify import manager_ids, notify
from app.models.firm import Organization
from app.services.pricing import apply_prices, priced_fields, prices_visible, project_items

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _write_entries(db: Session, report: WeeklyReport, entries) -> None:
    """Add the rows; a row naming a price list item gets its snapshot and amount."""
    project = db.get(Project, report.project_id) if report.project_id else None
    items = project_items(db, report.project_id)
    for e in entries:
        db.add(WorkEntry(
            report_id=report.id, day=e.day, hours=e.hours,
            area=e.area, objects=e.objects,
            description=e.description, work_code=e.work_code,
            **priced_fields(e, project, items),
        ))


def _out(db: Session, user: User, report: WeeklyReport) -> dict:
    """The report as its author may see it: prices hidden when the firm hides them."""
    data = ReportOut.model_validate(report).model_dump()
    project = db.get(Project, report.project_id) if report.project_id else None
    return apply_prices(data, report, project, prices_visible(db, user, project))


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
    if payload.week_number is not None:
        report.week_number = payload.week_number
    if payload.year is not None:
        report.year = payload.year
    if payload.project_id is not None and payload.project_id != report.project_id:
        if report.review_status is not None:
            raise HTTPException(status_code=409, detail="Report is locked")
        _ensure_own_project(payload.project_id, db, current_user)
        report.project_id = payload.project_id
    if payload.entries is not None:
        for entry in list(report.entries):
            db.delete(entry)
        db.flush()
        _write_entries(db, report, payload.entries)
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
    pdf_bytes = generate_report_pdf(report, wc_map, current_user, show_prices=show)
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
                                    show_prices=prices_visible(db, current_user, project))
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
    """Send a week on a firm project to the firm for approval."""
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
    report.review_status = "submitted"
    report.submitted_at = utcnow()
    report.worker_name = f"{current_user.name} {current_user.surname}".strip()
    if report.status == "draft":
        report.status = "saved"
    org = db.get(Organization, project.org_id)
    notify(
        db, manager_ids(db, org.id, exclude=current_user.id), "report_submitted",
        org_id=org.id, org=org.name, report_id=report.id, user=report.worker_name,
        project=project.name, week=report.week_number, year=report.year,
    )
    db.commit()
    db.refresh(report)
    return _out(db, current_user, report)
