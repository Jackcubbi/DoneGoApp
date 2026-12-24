"""m² totals: plain rows and whole price-list items in m²; sub-parts (stages on the same
m²), other units, hourly and % rows add nothing."""
from tests.test_firms import _firm, _join, _person, _uid
from tests.test_report_table import _pdf_text

ITEMS = {"items": [
    {"name": "Lattia", "kind": "qty", "unit": "m²", "price": 23, "children": [
        {"code": "1", "name": "Poraus", "kind": "qty", "unit": "m²", "price": 6.9}]},
    {"name": "Seinä", "kind": "qty", "unit": "M2", "price": 10, "children": []},
    {"name": "Lista", "kind": "qty", "unit": "jm", "price": 3, "children": []},
    {"name": "Lisä", "kind": "pct", "unit": None, "price": 10, "children": []},
], "show_prices": True}


def test_m2_totals_count_whole_items_not_stages(client):
    owner = _person(client, "m2-owner@example.com", role="company")
    firm = _firm(client, owner, name="Neliö Oy", base=1990001)
    w = _person(client, "m2-w@example.com")
    _join(client, owner, firm, w, "m2-w@example.com")
    proj = client.post(f"/api/firms/{firm['id']}/projects", headers=owner, json={"name": "Neliöt"}).json()
    client.put(f"/api/firms/{firm['id']}/projects/{proj['id']}/members", headers=owner,
               json={"user_ids": [_uid(client, w)]})
    url = f"/api/projects/{proj['id']}"
    saved = client.put(f"{url}/price-items", headers=owner, json=ITEMS).json()
    client.put(f"{url}/price-workers/{_uid(client, w)}", headers=owner, json={"price_list_id": saved["list"]["id"]})
    floor, wall, strip, extra = (i["id"] for i in saved["items"])
    stage = saved["items"][0]["children"][0]["id"]

    rep = client.post("/api/reports", headers=w, json={
        "week_number": 12, "year": 2026, "status": "saved", "project_id": proj["id"], "entries": [
            {"day": "Ma", "hours": "8", "price_item_id": floor, "quantity": "150"},
            {"day": "Ti", "hours": "4", "price_item_id": stage, "quantity": "65"},
            {"day": "Ke", "price_item_id": wall, "quantity": "12,5"},
            {"day": "To", "hours": "2", "area": "10", "description": "Paikkaus"},
            {"day": "Pe", "price_item_id": strip, "quantity": "7"},
            {"day": "La", "price_item_id": extra, "base_item_id": floor, "quantity": "20"},
        ]}).json()
    parts = {e["item_name"]: e["item_part"] for e in rep["entries"] if e["item_name"]}
    assert parts == {"Lattia": 0, "Poraus": 1, "Seinä": 0, "Lista": 0, "Lisä": 0}

    # The PDF's Yhteensä row carries the same m² total
    assert "172,5 m²" in _pdf_text(client.get(f"/api/reports/{rep['id']}/pdf", headers=w).content)

    # The worker's own statistics
    assert client.get("/api/stats/summary", headers=w).json()["total_area"] == 172.5
    weeks = client.get("/api/stats/by-week?year=2026", headers=w).json()
    assert weeks[0]["area"] == 172.5 and weeks[0]["hours"] == 14

    # The firm: report list, report card, week summary
    client.post(f"/api/reports/{rep['id']}/submit", headers=w)
    detail = client.get(f"/api/firms/{firm['id']}/reports/{rep['id']}", headers=owner).json()
    assert detail["area"] == 172.5 and detail["hours"] == 14
    client.post(f"/api/firms/{firm['id']}/reports/{rep['id']}/approve", headers=owner)
    summary = client.get(f"/api/firms/{firm['id']}/summary?year=2026&week=12", headers=owner).json()
    assert summary["area"] == 172.5


def test_backfill_marks_old_rows():
    from app.models.price_item import PriceItem
    from app.models.project import Project
    from app.models.user import User
    from app.models.weekly_report import WeeklyReport
    from app.models.work_entry import WorkEntry
    from app.services.pricing import backfill_item_part, entry_m2
    from tests.conftest import TestingSessionLocal

    with TestingSessionLocal() as db:
        u = User(name="Vanha", surname="Rivi", email="m2-old@example.com", password_hash="x")
        db.add(u)
        db.flush()
        p = Project(name="Vanha", user_id=u.id)
        db.add(p)
        db.flush()
        main = PriceItem(project_id=p.id, name="Lattia", kind="qty", unit="m²", price=1)
        db.add(main)
        db.flush()
        sub = PriceItem(project_id=p.id, parent_id=main.id, name="Poraus", kind="qty", unit="m²", price=1)
        db.add(sub)
        db.flush()
        r = WeeklyReport(user_id=u.id, project_id=p.id, week_number=1, year=2026, status="saved")
        db.add(r)
        db.flush()
        common = {"report_id": r.id, "day": "Ma", "item_kind": "qty", "item_unit": "m²"}
        db.add_all([WorkEntry(**common, price_item_id=main.id, item_name="Lattia", quantity="40"),
                    WorkEntry(**common, price_item_id=sub.id, item_name="Poraus", quantity="40"),
                    WorkEntry(**common, price_item_id=999999, item_name="Poistettu", quantity="40")])
        db.commit()
        assert backfill_item_part(db) >= 2
        rows = {e.item_name: e for e in db.query(WorkEntry).filter(WorkEntry.report_id == r.id)}
        assert (rows["Lattia"].item_part, rows["Poraus"].item_part, rows["Poistettu"].item_part) == (0, 1, None)
        assert [entry_m2(rows[n]) for n in ("Lattia", "Poraus", "Poistettu")] == [40.0, 0.0, 0.0]
        assert backfill_item_part(db) == 0
