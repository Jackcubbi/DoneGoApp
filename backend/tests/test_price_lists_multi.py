"""Several price lists per firm project, assigned to workers, with workers' own prices."""
import pytest

from tests.test_firms import _firm, _join, _person, _uid
from tests.test_price_lists import _ids, _items_payload


def _setup(client, tag, base):
    """A firm project with a default list, and two workers A and B on it."""
    owner = _person(client, f"{tag}-owner@example.com", role="company")
    firm = _firm(client, owner, name=f"Lista {tag} Oy", base=base)
    a = _person(client, f"{tag}-a@example.com")
    b = _person(client, f"{tag}-b@example.com")
    _join(client, owner, firm, a, f"{tag}-a@example.com")
    _join(client, owner, firm, b, f"{tag}-b@example.com")
    proj = client.post(f"/api/firms/{firm['id']}/projects", headers=owner, json={"name": "Monilista", "hour_price": 30}).json()
    client.put(f"/api/firms/{firm['id']}/projects/{proj['id']}/members", headers=owner,
               json={"user_ids": [_uid(client, a), _uid(client, b)]})
    url = f"/api/projects/{proj['id']}"
    payload = _items_payload()
    payload["show_prices"] = True
    saved = client.put(f"{url}/price-items", headers=owner, json=payload).json()
    return owner, firm, a, b, proj, url, saved


def _assign(client, owner, url, h, list_id):
    r = client.put(f"{url}/price-workers/{_uid(client, h)}", headers=owner, json={"price_list_id": list_id})
    assert r.status_code == 200, r.text


def _report(client, h, project_id, entries, week=20):
    r = client.post("/api/reports", headers=h, json={
        "week_number": week, "year": 2026, "status": "saved", "project_id": project_id, "entries": entries})
    assert r.status_code == 201, r.text
    return r.json()


def test_lists_create_copy_rename_default_delete(client):
    owner, firm, a, b, proj, url, saved = _setup(client, "ml1", 1960001)
    lists = client.get(f"{url}/price-lists", headers=owner).json()
    assert len(lists) == 1 and lists[0]["is_default"] and lists[0]["item_count"] == 4 and lists[0]["worker_count"] == 0
    default_id = lists[0]["id"]
    assert saved["list"]["id"] == default_id and saved["lists"][0]["id"] == default_id

    copy = client.post(f"{url}/price-lists", headers=owner, json={"name": "Asentajat", "copy_from_list_id": default_id})
    assert copy.status_code == 201
    copy_id = copy.json()["id"]
    got = client.get(f"{url}/price-items?list_id={copy_id}", headers=owner).json()
    assert [i["name"] for i in got["items"]] == ["VS5", "Tuntityö", "Kipsilisä"]
    assert got["items"][0]["children"][0]["name"] == "VS5 - XR66"
    assert got["items"][0]["id"] not in {i["id"] for i in saved["items"]}  # its own items
    assert got["notes"] == "Hinnat alv 0 %"
    empty = client.post(f"{url}/price-lists", headers=owner, json={"name": "Harjoittelijat"}).json()
    assert client.get(f"{url}/price-items?list_id={empty['id']}", headers=owner).json()["items"] == []

    assert client.patch(f"{url}/price-lists/{copy_id}", headers=owner, json={"name": "Asentajat 2"}).json()["name"] == "Asentajat 2"
    # The default list can't be deleted; a list of another project is not found
    assert client.delete(f"{url}/price-lists/{default_id}", headers=owner).status_code == 409
    other = client.post(f"/api/firms/{firm['id']}/projects", headers=owner, json={"name": "Toinen"}).json()
    assert client.get(f"/api/projects/{other['id']}/price-items?list_id={copy_id}", headers=owner).status_code == 404

    # Make the copy the default: only one default
    client.patch(f"{url}/price-lists/{copy_id}", headers=owner, json={"is_default": True})
    lists = client.get(f"{url}/price-lists", headers=owner).json()
    assert [x["id"] for x in lists if x["is_default"]] == [copy_id]
    assert client.get(f"{url}/price-items", headers=owner).json()["list"]["id"] == copy_id

    # Delete a list with a worker on it: the worker is left without a list
    _assign(client, owner, url, a, empty["id"])
    assert {x["id"]: x for x in client.get(f"{url}/price-lists", headers=owner).json()}[empty["id"]]["worker_count"] == 1
    assert client.delete(f"{url}/price-lists/{empty['id']}", headers=owner).status_code == 204
    workers = {w["user_id"]: w for w in client.get(f"{url}/price-workers", headers=owner).json()}
    assert workers[_uid(client, a)]["price_list_id"] is None
    assert client.get(f"{url}/price-items", headers=a).json()["items"] == []


def test_workers_get_their_own_list_and_prices(client):
    owner, firm, a, b, proj, url, saved = _setup(client, "ml2", 1960101)
    default_id = saved["list"]["id"]
    inst = client.post(f"{url}/price-lists", headers=owner,
                       json={"name": "Asentajat", "copy_from_list_id": default_id}).json()
    inst_items = client.get(f"{url}/price-items?list_id={inst['id']}", headers=owner).json()
    payload = {"items": [{**inst_items["items"][0], "price": 20, "children": inst_items["items"][0]["children"]},
                         *inst_items["items"][1:]], "notes": None}
    client.put(f"{url}/price-items?list_id={inst['id']}", headers=owner, json=payload)
    a_id, b_id = _uid(client, a), _uid(client, b)

    # No list chosen yet: no items, and an item id posted by hand becomes a plain row
    assert client.get(f"{url}/price-items", headers=b).json()["items"] == []
    plain = _report(client, b, proj["id"], [{"day": "Ma", "hours": "8", "price_item_id": saved["items"][0]["id"], "quantity": "10"}], week=19)
    assert plain["entries"][0]["price_item_id"] is None
    assert {p["id"]: p for p in client.get("/api/projects", headers=b).json()}[proj["id"]]["price_item_count"] == 0

    _assign(client, owner, url, a, inst["id"])
    _assign(client, owner, url, b, default_id)

    # Each worker sees only their list (with prices: show_prices is on); list_id is ignored for them
    seen_a = client.get(f"{url}/price-items?list_id={default_id}", headers=a).json()
    seen_b = client.get(f"{url}/price-items", headers=b).json()
    assert seen_a["items"][0]["price"] == 20 and seen_a["can_edit"] is False
    assert seen_a["list"]["name"] == "Asentajat"  # names the worker's picker group
    assert seen_b["items"][0]["price"] == 18
    assert "lists" not in seen_a
    a_vs5 = seen_a["items"][0]["id"]
    b_vs5 = seen_b["items"][0]["id"]
    assert {p["id"]: p for p in client.get("/api/projects", headers=a).json()}[proj["id"]]["price_item_count"] == 4

    rep_a = _report(client, a, proj["id"], [{"day": "Ma", "hours": "8", "price_item_id": a_vs5, "quantity": "10"},
                                            {"day": "Ti", "hours": "8", "price_item_id": b_vs5, "quantity": "10"}])
    assert rep_a["entries"][0]["amount"] == 200.0
    # An item of another list is not A's: it becomes a plain row (paid by hours)
    assert rep_a["entries"][1]["price_item_id"] is None and rep_a["entries"][1]["amount"] == 240.0
    rep_b = _report(client, b, proj["id"], [{"day": "Ma", "hours": "8", "price_item_id": b_vs5, "quantity": "10"}])
    assert rep_b["entries"][0]["amount"] == 180.0

    # A's own price on VS5
    ov = client.get(f"{url}/price-workers/{a_id}/overrides", headers=owner).json()
    assert ov["list"]["name"] == "Asentajat" and ov["items"][0]["list_price"] == 20 and ov["items"][0]["own_price"] is None
    saved_ov = client.put(f"{url}/price-workers/{a_id}/overrides", headers=owner,
                          json={"items": [{"item_id": a_vs5, "price": 21}]}).json()
    assert saved_ov["items"][0]["own_price"] == 21
    workers = {w["user_id"]: w for w in client.get(f"{url}/price-workers", headers=owner).json()}
    assert workers[a_id]["override_count"] == 1 and workers[b_id]["override_count"] == 0
    assert client.get(f"{url}/price-items", headers=a).json()["items"][0]["price"] == 21
    rep2 = _report(client, a, proj["id"], [{"day": "Ma", "hours": "8", "price_item_id": a_vs5, "quantity": "10"}], week=21)
    assert rep2["entries"][0]["amount"] == 210.0
    # B is not affected; the earlier saved report keeps its amount
    assert client.get(f"{url}/price-items", headers=b).json()["items"][0]["price"] == 18
    assert client.get(f"/api/reports/{rep_a['id']}", headers=a).json()["entries"][0]["amount"] == 200.0

    # The list price changes: A keeps the own price, other items follow the list
    hourly = inst_items["items"][1]
    payload["items"][1] = {**hourly, "price": 33}
    client.put(f"{url}/price-items?list_id={inst['id']}", headers=owner, json=payload)
    seen = client.get(f"{url}/price-items", headers=a).json()["items"]
    assert seen[0]["price"] == 21 and seen[1]["price"] == 33

    # Back to the list price; an item of another list is refused; % is capped
    client.put(f"{url}/price-workers/{a_id}/overrides", headers=owner, json={"items": [{"item_id": a_vs5, "price": None}]})
    assert client.get(f"{url}/price-items", headers=a).json()["items"][0]["price"] == 20
    assert client.put(f"{url}/price-workers/{a_id}/overrides", headers=owner,
                      json={"items": [{"item_id": b_vs5, "price": 1}]}).status_code == 400
    pct_id = seen[2]["id"]
    assert client.put(f"{url}/price-workers/{a_id}/overrides", headers=owner,
                      json={"items": [{"item_id": pct_id, "price": 5000}]}).status_code == 422


def test_moving_a_worker_keeps_their_draft_rows(client):
    owner, firm, a, b, proj, url, saved = _setup(client, "ml3", 1960201)
    default_id = saved["list"]["id"]
    inst = client.post(f"{url}/price-lists", headers=owner,
                       json={"name": "Asentajat", "copy_from_list_id": default_id}).json()
    a_id = _uid(client, a)
    client.put(f"{url}/price-workers/{a_id}", headers=owner, json={"price_list_id": inst["id"]})
    vs5 = client.get(f"{url}/price-items", headers=a).json()["items"][0]["id"]
    client.put(f"{url}/price-workers/{a_id}/overrides", headers=owner, json={"items": [{"item_id": vs5, "price": 25}]})
    rep = _report(client, a, proj["id"], [{"day": "Ma", "hours": "8", "price_item_id": vs5, "quantity": "4"}])
    assert rep["entries"][0]["amount"] == 100.0

    # Moved back to the default list: the own price goes, the open draft keeps its row
    client.put(f"{url}/price-workers/{a_id}", headers=owner, json={"price_list_id": default_id})
    assert client.get(f"{url}/price-workers/{a_id}/overrides", headers=owner).json()["list"]["id"] == default_id
    again = client.put(f"/api/reports/{rep['id']}", headers=a, json={"entries": [
        {"day": "Ma", "hours": "8", "price_item_id": vs5, "quantity": "6"}]}).json()
    e = again["entries"][0]
    assert e["price_item_id"] == vs5 and e["item_name"] == "VS5" and e["unit_price"] == 25 and e["amount"] == 150.0


def test_access_and_personal_projects(client):
    owner, firm, a, b, proj, url, saved = _setup(client, "ml4", 1960301)
    a_id = _uid(client, a)
    for method, path, body in [("get", "/price-lists", None), ("post", "/price-lists", {"name": "X"}),
                               ("get", "/price-workers", None),
                               ("put", f"/price-workers/{a_id}", {"price_list_id": saved["list"]["id"]}),
                               ("get", f"/price-workers/{a_id}/overrides", None)]:
        r = getattr(client, method)(f"{url}{path}", headers=a, **({"json": body} if body else {}))
        assert r.status_code == 404, (path, r.status_code)
    # A user who isn't on the project has no own prices there
    outsider = _person(client, "ml4-out@example.com")
    _join(client, owner, firm, outsider, "ml4-out@example.com")
    assert client.get(f"{url}/price-workers/{_uid(client, outsider)}/overrides", headers=owner).status_code == 404

    # Personal projects have one list: no list or worker endpoints
    me = _person(client, "ml4-own@example.com", role="light_entrepreneur")
    p = client.post("/api/projects", headers=me, json={"name": "Oma"}).json()
    client.put(f"/api/projects/{p['id']}/price-items", headers=me, json=_items_payload())
    assert client.post(f"/api/projects/{p['id']}/price-lists", headers=me, json={"name": "X"}).status_code == 400
    assert client.get(f"/api/projects/{p['id']}/price-workers", headers=me).status_code == 400
    assert "lists" not in client.get(f"/api/projects/{p['id']}/price-items", headers=me).json()


def test_cleanup_when_worker_leaves_and_project_goes(client):
    from app.models.price_item import PriceItem, PriceList, PriceOverride
    from tests.conftest import TestingSessionLocal

    owner, firm, a, b, proj, url, saved = _setup(client, "ml5", 1960401)
    a_id = _uid(client, a)
    vs5 = saved["items"][0]["id"]
    client.put(f"{url}/price-workers/{a_id}/overrides", headers=owner, json={"items": [{"item_id": vs5, "price": 30}]})
    client.put(f"/api/firms/{firm['id']}/projects/{proj['id']}/members", headers=owner, json={"user_ids": [_uid(client, b)]})
    with TestingSessionLocal() as db:
        assert db.query(PriceOverride).filter(PriceOverride.user_id == a_id).count() == 0

    client.post(f"{url}/price-lists", headers=owner, json={"name": "Toinen"})
    assert client.delete(f"/api/projects/{proj['id']}", headers=owner).status_code in (200, 204)
    with TestingSessionLocal() as db:
        assert db.query(PriceList).filter(PriceList.project_id == proj["id"]).count() == 0
        assert db.query(PriceItem).filter(PriceItem.project_id == proj["id"]).count() == 0


def test_startup_moves_old_items_to_a_default_list():
    from app.models.firm import ProjectMember
    from app.models.price_item import PriceItem, PriceList
    from app.models.project import Project
    from app.models.user import User
    from app.services.pricing import ensure_default_price_lists
    from tests.conftest import TestingSessionLocal

    with TestingSessionLocal() as db:
        u = User(name="Vanha", surname="Lista", email="ml-old@example.com", password_hash="x")
        db.add(u)
        db.flush()
        p = Project(name="Vanha", user_id=u.id, price_notes="Vanhat muistiinpanot")
        db.add(p)
        db.flush()
        db.add_all([PriceItem(project_id=p.id, name="A", kind="qty", unit="m²", price=1),
                    PriceItem(project_id=p.id, name="B", kind="qty", unit="kpl", price=2)])
        db.add(ProjectMember(project_id=p.id, user_id=u.id))
        db.commit()
        assert ensure_default_price_lists(db) >= 1
        lists = db.query(PriceList).filter(PriceList.project_id == p.id).all()
        assert len(lists) == 1 and lists[0].is_default and lists[0].notes == "Vanhat muistiinpanot"
        assert {i.price_list_id for i in db.query(PriceItem).filter(PriceItem.project_id == p.id)} == {lists[0].id}
        # The project's workers saw that list until now: they stay on it
        assert db.query(ProjectMember).filter(ProjectMember.project_id == p.id).one().price_list_id == lists[0].id
        assert ensure_default_price_lists(db) == 0
        assert db.query(PriceList).filter(PriceList.project_id == p.id).count() == 1
