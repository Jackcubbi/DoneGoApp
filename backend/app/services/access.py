"""Who may see or change firm data. Everything else answers 404, like a missing row."""
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.firm import OrgMember, Organization, ProjectMember
from app.models.project import Project
from app.models.user import User

JOINER_ROLES = ("employee", "light_entrepreneur", "freelancer")  # account roles that join firms
MANAGE = {"owner", "manager"}


def membership(db: Session, user_id: int, org_id: int, *, active: bool = True) -> OrgMember | None:
    q = db.query(OrgMember).filter(OrgMember.org_id == org_id, OrgMember.user_id == user_id)
    if active:
        q = q.filter(OrgMember.status == "active")
    return q.first()


def require_member(db: Session, user: User, org_id: int, roles: set[str] | None = None):
    """Return (org, membership) or raise: 404 for outsiders, 403 for a too-low role."""
    org = db.get(Organization, org_id)
    member = membership(db, user.id, org_id) if org else None
    if not org or not member:
        raise HTTPException(status_code=404, detail="Firm not found")
    if roles and member.role not in roles:
        raise HTTPException(status_code=403, detail="Not allowed")
    return org, member


def firm_project(db: Session, org_id: int, project_id: int) -> Project:
    project = db.query(Project).filter(Project.id == project_id, Project.org_id == org_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def can_manage_project(db: Session, user: User, project: Project) -> bool:
    if project.org_id is None:
        return project.user_id == user.id
    m = membership(db, user.id, project.org_id)
    return bool(m and m.role in MANAGE)


def can_report_on(db: Session, user: User, project: Project | None) -> bool:
    """Own personal project, or a firm project the user is assigned to (managers: any)."""
    if project is None:
        return False
    if project.org_id is None:
        return project.user_id == user.id
    m = membership(db, user.id, project.org_id)
    if not m:
        return False
    if m.role in MANAGE:
        return True
    return (
        db.query(ProjectMember)
        .filter(ProjectMember.project_id == project.id, ProjectMember.user_id == user.id)
        .first()
        is not None
    )


def reportable_project_ids(db: Session, user: User) -> list[int]:
    """Firm projects this user may report on (personal ones are queried by owner)."""
    managed = [
        pid
        for (pid,) in db.query(Project.id)
        .join(OrgMember, OrgMember.org_id == Project.org_id)
        .filter(OrgMember.user_id == user.id, OrgMember.status == "active", OrgMember.role.in_(MANAGE))
    ]
    assigned = [
        pid
        for (pid,) in db.query(ProjectMember.project_id)
        .join(Project, Project.id == ProjectMember.project_id)
        .join(OrgMember, (OrgMember.org_id == Project.org_id) & (OrgMember.user_id == ProjectMember.user_id))
        .filter(ProjectMember.user_id == user.id, OrgMember.status == "active")
    ]
    return sorted(set(managed) | set(assigned))
