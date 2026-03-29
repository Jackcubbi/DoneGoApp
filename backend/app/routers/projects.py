from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.project import Project
from app.models.weekly_report import WeeklyReport
from app.models.work_entry import WorkEntry
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectOut
from app.dependencies import get_current_user

router = APIRouter(prefix="/api/projects", tags=["projects"])


def _get_own_project(project_id: int, db: Session, user: User) -> Project:
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.user_id == user.id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("", response_model=list[ProjectOut])
def list_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Project)
        .filter(Project.user_id == current_user.id)
        .order_by(Project.created_at.desc())
        .all()
    )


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


@router.put("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_own_project(project_id, db, current_user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=204)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_own_project(project_id, db, current_user)
    # Explicitly delete all work entries and reports for this project
    # so they are removed regardless of SQLite FK enforcement state.
    report_ids = [
        r.id
        for r in db.query(WeeklyReport.id)
        .filter(WeeklyReport.project_id == project_id)
        .all()
    ]
    if report_ids:
        db.query(WorkEntry).filter(WorkEntry.report_id.in_(report_ids)).delete(
            synchronize_session=False
        )
        db.query(WeeklyReport).filter(WeeklyReport.id.in_(report_ids)).delete(
            synchronize_session=False
        )
    db.delete(project)
    db.commit()
