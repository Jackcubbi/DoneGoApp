from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.firm import OrgMember, Organization, ProjectMember, SiteLink
from app.models.price_item import PriceItem
from app.models.project import Project
from app.models.weekly_report import WeeklyReport
from app.models.work_entry import WorkEntry
from app.models.time_entry import TimeEntry
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectOut
from app.dependencies import get_current_user
from app.services.pricing import delete_price_items, member_list
from app.services.access import MANAGE, can_manage_project, is_paused, paused_org_ids, reportable_project_ids

router = APIRouter(prefix="/api/projects", tags=["projects"])


def managed_org_ids(db: Session, user: User) -> set[int]:
    """Firms this user runs (a paused firm is not run by anyone)."""
    mine = {
        oid
        for (oid,) in db.query(OrgMember.org_id).filter(
            OrgMember.user_id == user.id, OrgMember.status == "active", OrgMember.role.in_(MANAGE)
        )
    }
    return mine - paused_org_ids(db) if mine else mine


def project_out(db: Session, project: Project, managed: set[int], user_id: int | None = None) -> dict:
    """A project as this user may see it: firm prices for the firm's managers, and for
    its workers when the owner shows prices (as services.pricing.prices_visible).
    A firm project's worker (`user_id`) counts the items of their own price list."""
    data = ProjectOut.model_validate(project).model_dump()
    if project.org_id is not None and project.org_id not in managed and user_id is not None:
        pl = member_list(db, project, user_id)
        data["price_item_count"] = (
            db.query(PriceItem).filter(PriceItem.price_list_id == pl.id).count() if pl else 0
        )
    else:
        data["price_item_count"] = db.query(PriceItem).filter(PriceItem.project_id == project.id).count()
    if project.org_id is not None:
        org = db.get(Organization, project.org_id)
        data["org"] = {"id": org.id, "name": org.name} if org else None
        data["can_manage"] = project.org_id in managed
        data["paused"] = bool(org) and is_paused(db, org)  # no new reports to a paused firm
        if not data["can_manage"] and not project.show_prices:
            data["hour_price"] = data["m2_price"] = None
    return data


def _get_manageable_project(project_id: int, db: Session, user: User) -> Project:
    project = db.get(Project, project_id)
    if not project or not can_manage_project(db, user, project):
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def delete_project_rows(db: Session, project: Project) -> None:
    """Delete a project (no commit).

    Personal project: its reports go with it. Firm project: the workers keep their
    reports (detached), assignments and site links are removed.
    """
    if project.org_id is None:
        report_ids = [r for (r,) in db.query(WeeklyReport.id).filter(WeeklyReport.project_id == project.id)]
        if report_ids:
            db.query(WorkEntry).filter(WorkEntry.report_id.in_(report_ids)).delete(synchronize_session=False)
            db.query(WeeklyReport).filter(WeeklyReport.id.in_(report_ids)).delete(synchronize_session=False)
    else:
        db.query(WeeklyReport).filter(WeeklyReport.project_id == project.id).update(
            {WeeklyReport.project_id: None}, synchronize_session=False
        )
        db.query(ProjectMember).filter(ProjectMember.project_id == project.id).delete(synchronize_session=False)
        db.query(Project).filter(Project.parent_project_id == project.id).update(
            {Project.parent_project_id: None}, synchronize_session=False
        )
        db.query(SiteLink).filter(
            (SiteLink.parent_project_id == project.id) | (SiteLink.child_project_id == project.id)
        ).delete(synchronize_session=False)
    # Timer runs: a running one ends with the project, finished ones lose the link
    db.query(TimeEntry).filter(TimeEntry.project_id == project.id, TimeEntry.status.in_(("running", "paused"))).delete(
        synchronize_session=False)
    db.query(TimeEntry).filter(TimeEntry.project_id == project.id).update(
        {TimeEntry.project_id: None}, synchronize_session=False)
    # The price list goes with the project (report rows keep their own snapshot)
    delete_price_items(db, [project.id])
    db.query(Project).filter(Project.id == project.id).delete(synchronize_session=False)


@router.get("")
def list_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Personal projects plus the firm projects this user reports on."""
    firm_ids = reportable_project_ids(db, current_user)
    rows = (
        db.query(Project)
        .filter(
            ((Project.user_id == current_user.id) & Project.org_id.is_(None))
            | Project.id.in_(firm_ids or [-1])
        )
        .order_by(Project.created_at.desc())
        .all()
    )
    managed = managed_org_ids(db, current_user)
    return [project_out(db, p, managed, current_user.id) for p in rows]


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = Project(
        user_id=current_user.id,
        project_code=payload.project_code,
        name=payload.name,
        address=payload.address,
        general_company=payload.general_company,
        employer=payload.employer,
        hour_price=payload.hour_price,
        m2_price=payload.m2_price,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.put("/{project_id}")
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_manageable_project(project_id, db, current_user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project_out(db, project, managed_org_ids(db, current_user))


@router.delete("/{project_id}", status_code=204)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_manageable_project(project_id, db, current_user)
    delete_project_rows(db, project)
    db.commit()
