"""A project's price lists (hinnasto): view, edit, import from a PDF, copy.

Each project has its own lists, made from that project's price documents. A firm
project may have several lists (e.g. one per group of workers); each worker uses
one of them (the default if none is assigned) and may have own prices on top
(overrides). Import and copy only return a draft: the user reviews and edits it,
then saves with PUT.
"""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.firm import ProjectMember
from app.models.price_item import PriceItem, PriceList, PriceOverride
from app.models.project import Project
from app.models.user import User
from app.models.weekly_report import WeeklyReport
from app.schemas.project import (
    MAX_PRICE_LISTS, PriceListCreateIn, PriceListIn, PriceListMetaIn, PriceOverridesIn, WorkerHourPriceIn,
    WorkerListIn,
)
from app.services.access import can_manage_project, can_report_on
from app.services.price_pdf import PriceListError, parse_pdf
from app.services.pricing import (
    default_list, effective_items, list_items, member_list, overrides_for, prices_visible, rated_project,
)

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


def _item_out(i, visible: bool) -> dict:
    return {"id": i.id, "code": i.code, "name": i.name, "kind": i.kind, "unit": i.unit,
            "price": i.price if visible else None}


def _tree(rows, out) -> list[dict]:
    """Main items with their sub-parts; `out(item)` gives one item's fields."""
    rows = sorted(rows, key=lambda r: (r.position, r.id))
    kids: dict[int, list] = {}
    for r in rows:
        if r.parent_id is not None:
            kids.setdefault(r.parent_id, []).append(r)
    return [{**out(m), "children": [out(c) for c in kids.get(m.id, [])]} for m in rows if m.parent_id is None]


def _list_meta(pl: PriceList | None) -> dict | None:
    return {"id": pl.id, "name": pl.name, "is_default": bool(pl.is_default)} if pl else None


def _lists_summary(db: Session, project: Project) -> list[dict]:
    """The project's lists for its managers: items and workers per list."""
    lists = (db.query(PriceList).filter(PriceList.project_id == project.id)
             .order_by(PriceList.position, PriceList.id).all())
    members = db.query(ProjectMember).filter(ProjectMember.project_id == project.id).all()
    out = []
    for pl in lists:
        workers = sum(1 for m in members if m.price_list_id == pl.id)
        out.append({**_list_meta(pl),
                    "item_count": db.query(PriceItem).filter(PriceItem.price_list_id == pl.id).count(),
                    "worker_count": workers})
    return out


def _manager_list(db: Session, project: Project, list_id: int | None) -> PriceList:
    if list_id is None:
        return default_list(db, project.id)
    pl = db.get(PriceList, list_id)
    if pl is None or pl.project_id != project.id:
        raise HTTPException(status_code=404, detail="Price list not found")
    return pl


def price_list_out(db: Session, user: User, project: Project, list_id: int | None = None) -> dict:
    """A manager sees the chosen list (default: the default list) as it is; a worker
    sees their own list with their own prices, read-only."""
    manager = can_manage_project(db, user, project)
    visible = prices_visible(db, user, project)
    if manager:
        pl = _manager_list(db, project, list_id)
        rows = list_items(db, pl.id)
    else:
        pl = member_list(db, project, user.id)
        rows = list(effective_items(db, project, user.id).values())
    out = {
        "items": _tree(rows, lambda i: _item_out(i, visible)),
        "notes": pl.notes if pl else None,
        # The list's name heads the worker's item picker
        "list": _list_meta(pl),
        "show_prices": bool(project.show_prices),
        "prices_visible": visible,
        "can_edit": manager,
        "is_firm": project.org_id is not None,
        # The user's own hour price on a firm project (else the project's)
        "hour_price": rated_project(db, project, user.id).hour_price if visible else None,
        "m2_price": project.m2_price if visible else None,
    }
    if manager and project.org_id is not None:
        out["lists"] = _lists_summary(db, project)
    return out


@router.get("/{project_id}/price-items")
def get_price_list(project_id: int, list_id: int | None = None,
                   db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    out = price_list_out(db, user, _project(db, user, project_id), list_id)
    # A new report starts with the switches of the caller's previous one here
    last = (db.query(WeeklyReport)
            .filter(WeeklyReport.user_id == user.id, WeeklyReport.project_id == project_id)
            .order_by(WeeklyReport.year.desc(), WeeklyReport.week_number.desc(), WeeklyReport.id.desc())
            .first())
    out["last_columns"] = last.resolved_columns if last else None
    db.commit()  # a project's default list is made on first use
    return out


def _delete_items(db: Session, items: list[PriceItem]) -> None:
    """Delete items with their workers' own prices (sub-parts first). No commit."""
    if not items:
        return
    ids = [i.id for i in items]
    db.query(PriceOverride).filter(PriceOverride.item_id.in_(ids)).delete(synchronize_session=False)
    for i in items:
        i.parent_id = None
    db.flush()
    for i in items:
        db.delete(i)
    db.flush()


@router.put("/{project_id}/price-items")
def save_price_list(
    project_id: int, payload: PriceListIn, list_id: int | None = None,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    """Replace one list. Items sent with their id keep it, so report rows and workers'
    own prices still point to them."""
    project = _project(db, user, project_id, manage=True)
    pl = _manager_list(db, project, list_id)
    existing = {i.id: i for i in list_items(db, pl.id)}
    kept: set[int] = set()
    position = 0

    def put(data, parent_id):
        nonlocal position
        item = existing.get(data.id) if data.id is not None else None
        if item is None:
            item = PriceItem(project_id=project.id, price_list_id=pl.id)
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

    _delete_items(db, [i for i_id, i in existing.items() if i_id not in kept])

    pl.notes = (payload.notes or "").strip() or None
    if payload.show_prices is not None and project.org_id is not None:
        project.show_prices = payload.show_prices
    db.commit()
    return price_list_out(db, user, project, pl.id)


# ── several lists (firm projects) ────────────────────────────────────────

def _firm_project(db: Session, user: User, project_id: int) -> Project:
    project = _project(db, user, project_id, manage=True)
    if project.org_id is None:
        raise HTTPException(status_code=400, detail="Only firm projects have several price lists")
    return project


@router.get("/{project_id}/price-lists")
def get_price_lists(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = _firm_project(db, user, project_id)
    default_list(db, project.id)
    db.commit()
    return _lists_summary(db, project)


@router.post("/{project_id}/price-lists", status_code=201)
def create_price_list(project_id: int, payload: PriceListCreateIn,
                      db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """A new list: empty, or a copy (items and notes) of one of the project's lists."""
    project = _firm_project(db, user, project_id)
    default_list(db, project.id)
    lists = db.query(PriceList).filter(PriceList.project_id == project.id).all()
    if len(lists) >= MAX_PRICE_LISTS:
        raise HTTPException(status_code=400, detail="Too many price lists")
    src = _manager_list(db, project, payload.copy_from_list_id) if payload.copy_from_list_id else None
    pl = PriceList(project_id=project.id, name=payload.name, is_default=False,
                   position=max((x.position for x in lists), default=0) + 1,
                   notes=src.notes if src else None)
    db.add(pl)
    db.flush()
    if src is not None:
        new_ids: dict[int, int] = {}
        for i in sorted(list_items(db, src.id), key=lambda r: (r.parent_id is not None, r.position, r.id)):
            copy = PriceItem(project_id=project.id, price_list_id=pl.id, position=i.position, code=i.code,
                             name=i.name, kind=i.kind, unit=i.unit, price=i.price,
                             parent_id=new_ids.get(i.parent_id) if i.parent_id else None)
            db.add(copy)
            db.flush()
            new_ids[i.id] = copy.id
    db.commit()
    return _list_meta(pl)


@router.patch("/{project_id}/price-lists/{list_id}")
def update_price_list(project_id: int, list_id: int, payload: PriceListMetaIn,
                      db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = _firm_project(db, user, project_id)
    pl = _manager_list(db, project, list_id)
    if payload.name:
        pl.name = payload.name
    if payload.is_default:
        for other in db.query(PriceList).filter(PriceList.project_id == project.id):
            other.is_default = other.id == pl.id
    db.commit()
    return _list_meta(pl)


@router.delete("/{project_id}/price-lists/{list_id}", status_code=204)
def delete_price_list(project_id: int, list_id: int,
                      db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Its workers are left without a list; saved reports keep their prices."""
    project = _firm_project(db, user, project_id)
    pl = _manager_list(db, project, list_id)
    if pl.is_default:
        raise HTTPException(status_code=409, detail="The default list can't be deleted")
    (db.query(ProjectMember).filter(ProjectMember.project_id == project.id, ProjectMember.price_list_id == pl.id)
     .update({ProjectMember.price_list_id: None}, synchronize_session=False))
    _delete_items(db, list_items(db, pl.id))
    db.delete(pl)
    db.commit()


# ── workers: their list and their own prices (firm projects) ─────────────

def _member(db: Session, project: Project, user_id: int) -> ProjectMember:
    pm = db.query(ProjectMember).filter(ProjectMember.project_id == project.id,
                                        ProjectMember.user_id == user_id).first()
    if pm is None:
        raise HTTPException(status_code=404, detail="Not a worker of this project")
    return pm


@router.get("/{project_id}/price-workers")
def get_price_workers(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = _firm_project(db, user, project_id)
    rows = (db.query(ProjectMember, User).join(User, User.id == ProjectMember.user_id)
            .filter(ProjectMember.project_id == project.id).all())
    out = []
    for pm, u in rows:
        pl = member_list(db, project, u.id)
        ids = [i.id for i in list_items(db, pl.id)] if pl else []
        out.append({"user_id": u.id, "name": f"{u.name} {u.surname}".strip(),
                    "price_list_id": pl.id if pl else None,
                    "hour_price": pm.hour_price,  # None: the project's hour price
                    "override_count": len(overrides_for(db, u.id, ids))})
    db.commit()
    return sorted(out, key=lambda r: r["name"].lower())


@router.put("/{project_id}/price-workers/{user_id}/hour-price")
def set_worker_hour_price(project_id: int, user_id: int, payload: WorkerHourPriceIn,
                          db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The worker's own hour price on this project; null: back to the project's."""
    project = _firm_project(db, user, project_id)
    pm = _member(db, project, user_id)
    pm.hour_price = payload.hour_price
    db.commit()
    return {"user_id": user_id, "hour_price": pm.hour_price, "project_hour_price": project.hour_price}


@router.put("/{project_id}/price-workers/{user_id}")
def set_worker_list(project_id: int, user_id: int, payload: WorkerListIn,
                    db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Put a worker on a list, or on none. Their own prices were for the old list's items: they go."""
    project = _firm_project(db, user, project_id)
    pm = _member(db, project, user_id)
    pl = _manager_list(db, project, payload.price_list_id) if payload.price_list_id is not None else None
    old = member_list(db, project, user_id)
    if old is not None and (pl is None or old.id != pl.id):
        old_ids = [i.id for i in list_items(db, old.id)] if old else []
        if old_ids:
            (db.query(PriceOverride).filter(PriceOverride.user_id == user_id, PriceOverride.item_id.in_(old_ids))
             .delete(synchronize_session=False))
    pm.price_list_id = pl.id if pl else None
    db.commit()
    return {"user_id": user_id, "price_list_id": pm.price_list_id}


def _overrides_out(db: Session, project: Project, user_id: int) -> dict:
    pl = member_list(db, project, user_id)
    items = effective_items(db, project, user_id)
    return {
        "list": _list_meta(pl),
        "items": _tree(items.values(), lambda i: {
            "id": i.id, "code": i.code, "name": i.name, "kind": i.kind, "unit": i.unit,
            "list_price": i.list_price, "own_price": i.price if i.overridden else None}),
        "hour_price": rated_project(db, project, user_id).hour_price,  # the worker's own, if set
    }


@router.get("/{project_id}/price-workers/{user_id}/overrides")
def get_worker_overrides(project_id: int, user_id: int,
                         db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = _firm_project(db, user, project_id)
    _member(db, project, user_id)
    out = _overrides_out(db, project, user_id)
    db.commit()
    return out


@router.put("/{project_id}/price-workers/{user_id}/overrides")
def save_worker_overrides(project_id: int, user_id: int, payload: PriceOverridesIn,
                          db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The worker's own prices for items of their list; a null price means the list price."""
    project = _firm_project(db, user, project_id)
    _member(db, project, user_id)
    pl = member_list(db, project, user_id)
    items = {i.id: i for i in list_items(db, pl.id)} if pl else {}
    if any(o.item_id not in items for o in payload.items):
        raise HTTPException(status_code=400, detail="Item is not in the worker's price list")
    if any(o.price is not None and items[o.item_id].kind == "pct" and o.price > 1000 for o in payload.items):
        raise HTTPException(status_code=422, detail="Percentage too large")
    existing = {o.item_id: o for o in db.query(PriceOverride).filter(
        PriceOverride.user_id == user_id, PriceOverride.item_id.in_(list(items) or [-1]))}
    for o in payload.items:
        row = existing.get(o.item_id)
        if o.price is None or o.price == items[o.item_id].price:
            if row is not None:  # back to the list price
                db.delete(row)
                existing.pop(o.item_id)
        elif row is None:
            db.add(PriceOverride(project_id=project.id, user_id=user_id, item_id=o.item_id, price=o.price))
        else:
            row.price = o.price
    db.commit()
    return _overrides_out(db, project, user_id)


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
