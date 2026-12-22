"""A project's price list (hinnasto): view, edit, import from a PDF, copy from another project.

Each project has its own list, made from that project's price document. Import and
copy only return a draft: the user reviews and edits it, then saves with PUT.
"""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.price_item import PriceItem
from app.models.project import Project
from app.models.user import User
from app.schemas.project import PriceListIn
from app.services.access import can_manage_project, can_report_on
from app.services.price_pdf import PriceListError, parse_pdf
from app.services.pricing import prices_visible

router = APIRouter(prefix="/api/projects", tags=["price-lists"])

MAX_PDF_BYTES = 5 * 1024 * 1024
_PDF_ERRORS = {
    "no text": "PDF has no text",
    "encrypted": "PDF is encrypted",
    "too many pages": "PDF has too many pages",
    "unreadable": "PDF can't be read",
}


def _project(db: Session, user: User, project_id: int, *, manage: bool = False) -> Project:
    project = db.get(Project, project_id)
    allowed = project is not None and (
        can_manage_project(db, user, project) if manage
        else can_manage_project(db, user, project) or can_report_on(db, user, project)
    )
    if not allowed:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def _item_out(i: PriceItem, visible: bool) -> dict:
    return {"id": i.id, "code": i.code, "name": i.name, "kind": i.kind, "unit": i.unit,
            "price": i.price if visible else None}


def price_list_out(db: Session, user: User, project: Project) -> dict:
    visible = prices_visible(db, user, project)
    rows = (
        db.query(PriceItem).filter(PriceItem.project_id == project.id)
        .order_by(PriceItem.position, PriceItem.id).all()
    )
    mains = [r for r in rows if r.parent_id is None]
    kids: dict[int, list[PriceItem]] = {}
    for r in rows:
        if r.parent_id is not None:
            kids.setdefault(r.parent_id, []).append(r)
    return {
        "items": [{**_item_out(m, visible), "children": [_item_out(c, visible) for c in kids.get(m.id, [])]}
                  for m in mains],
        "notes": project.price_notes,
        "show_prices": bool(project.show_prices),
        "prices_visible": visible,
        "can_edit": can_manage_project(db, user, project),
        "is_firm": project.org_id is not None,
        "hour_price": project.hour_price if visible else None,
    }


@router.get("/{project_id}/price-items")
def get_price_list(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return price_list_out(db, user, _project(db, user, project_id))


@router.put("/{project_id}/price-items")
def save_price_list(
    project_id: int, payload: PriceListIn,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    """Replace the list. Items sent with their id keep it, so report rows still point to them."""
    project = _project(db, user, project_id, manage=True)
    existing = {i.id: i for i in db.query(PriceItem).filter(PriceItem.project_id == project.id)}
    kept: set[int] = set()
    position = 0

    def put(data, parent_id):
        nonlocal position
        item = existing.get(data.id) if data.id is not None else None
        if item is None:
            item = PriceItem(project_id=project.id)
            db.add(item)
        item.parent_id = parent_id
        item.position = position
        item.code = data.code or None
        item.name = data.name
        item.kind = data.kind
        item.unit = (data.unit or None) if data.kind != "pct" else None
        item.price = data.price
        position += 1
        db.flush()
        kept.add(item.id)
        return item

    for main in payload.items:
        parent = put(main, None)
        for child in main.children:
            put(child, parent.id)

    gone = [i for i_id, i in existing.items() if i_id not in kept]
    for i in gone:
        i.parent_id = None
    db.flush()
    for i in gone:
        db.delete(i)

    project.price_notes = (payload.notes or "").strip() or None
    if payload.show_prices is not None and project.org_id is not None:
        project.show_prices = payload.show_prices
    db.commit()
    return price_list_out(db, user, project)


@router.post("/{project_id}/price-items/import")
async def import_price_list(
    project_id: int, file: UploadFile = File(...),
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    """Read a price list from a PDF and return it as a draft (nothing is saved)."""
    _project(db, user, project_id, manage=True)
    data = await file.read(MAX_PDF_BYTES + 1)
    if len(data) > MAX_PDF_BYTES:
        raise HTTPException(status_code=413, detail="PDF too large")
    if not data.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="Not a PDF")
    try:
        result = parse_pdf(data)
    except PriceListError as e:
        raise HTTPException(status_code=400, detail=_PDF_ERRORS.get(str(e), "PDF can't be read")) from e
    return result


@router.post("/{project_id}/price-items/copy-from/{other_id}")
def copy_price_list(
    project_id: int, other_id: int,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    """Another project's list as a draft for this one (nothing is saved)."""
    _project(db, user, project_id, manage=True)
    other = _project(db, user, other_id, manage=True)
    src = price_list_out(db, user, other)

    def draft(i):
        return {k: i[k] for k in ("code", "name", "kind", "unit", "price")}

    return {
        "items": [{**draft(m), "children": [draft(c) for c in m["children"]]} for m in src["items"]],
        "notes": src["notes"],
        "unparsed": [],
    }
