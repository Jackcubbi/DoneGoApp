"""The timer (Ajastin): Start / breaks / Stop book a row into the week report of the
start day, rounded by the project's setting; firm and admin switches; live list."""
from datetime import datetime, timedelta

from app.models.time_entry import TimeEntry
from app.services import app_settings
from app.services import timer as svc
from tests.conftest import TestingSessionLocal
from tests.test_firms import _firm, _join, _person, _uid


def _shift(entry_id, *, start=None, paused=None, breaks=None):
    """Move a run back in time (the tests can't wait hours)."""
    with TestingSessionLocal() as db:
        e = db.get(TimeEntry, entry_id)
        if start is not None:
            e.started_at = start
        if paused is not None:
            e.paused_at = paused
        if breaks is not None:
            e.break_seconds = breaks
        db.commit()


def _now():
    return svc.utcnow()


def _setup(client, tag, base):
    owner = _person(client, f"{tag}-owner@example.com", role="company")
    firm = _firm(client, owner, name=f"Ajastin {tag} Oy", base=base)
    w = _person(client, f"{tag}-w@example.com")
    _join(client, owner, firm, w, f"{tag}-w@example.com")
    proj = client.post(f"/api/firms/{firm['id']}/projects", headers=owner,
                       json={"name": "Työmaa", "hour_price": 30}).json()
    client.put(f"/api/firms/{firm['id']}/projects/{proj['id']}/members", headers=owner,
               json={"user_ids": [_uid(client, w)]})
    return owner, firm, w, proj


def test_rounding_rules():
    assert svc.rounded_minutes(7 * 60 + 29, 0, None) == 7  # whole minutes
    assert svc.rounded_minutes(22 * 60, 15, None) == 15
    assert svc.rounded_minutes(23 * 60, 15, None) == 30
    assert svc.rounded_minutes(16 * 60, 15, "up") == 30
    assert svc.rounded_minutes(15 * 60, 15, "up") == 15
    assert svc.rounded_minutes(0, 30, "up") == 0


def test_start_break_stop_books_the_start_day(client):
    owner, firm, w, proj = _setup(client, "tm1", 1995001)
    state = client.get("/api/timer", headers=w).json()
    assert state["enabled"] and state["entry"] is None
    assert proj["id"] in [p["id"] for p in state["projects"]]

    # The owner rounds to 15 minutes on this project
    s = client.put(f"/api/timer/projects/{proj['id']}/settings", headers=owner,
                   json={"timer_round": 15, "remind_start": "07:30", "remind_days": [5, 1, 1]})
    assert s.status_code == 200 and s.json()["remind_days"] == [1, 5]
    assert client.put(f"/api/timer/projects/{proj['id']}/settings", headers=w, json={}).status_code == 404
    assert client.put(f"/api/timer/projects/{proj['id']}/settings", headers=owner,
                      json={"remind_stop": "25:00"}).status_code == 422

    r = client.post("/api/timer/start", headers=w, json={"project_id": proj["id"], "tz": "Europe/Helsinki"})
    assert r.status_code == 200, r.text
    run = r.json()
    assert client.post("/api/timer/start", headers=w, json={"project_id": proj["id"]}).status_code == 409

    assert client.post("/api/timer/pause", headers=w).json()["status"] == "paused"
    assert client.post("/api/timer/pause", headers=w).status_code == 409
    assert client.post("/api/timer/resume", headers=w).json()["status"] == "running"

    # Started 8 h 10 min ago with a 30 min break -> 7 h 40 min -> 7.75 h at 15 min
    start = _now() - timedelta(hours=8, minutes=10)
    _shift(run["id"], start=start, breaks=30 * 60)
    stop = client.post("/api/timer/stop", headers=w, json={"task": {"task_kind": "own", "description": "Purku"}})
    assert stop.status_code == 200, stop.text
    out = stop.json()
    assert out["hours"] == "7.75"
    year, week, day = svc.start_day(TimeEntry(started_at=start, tz="Europe/Helsinki"))
    assert (out["year"], out["week"], out["day"]) == (year, week, day)

    rep = client.get(f"/api/reports/{out['report_id']}", headers=w).json()
    assert rep["week_number"] == week and rep["status"] == "draft"
    row = rep["entries"][0]
    assert row["day"] == day and row["hours"] == "7.75" and row["description"] == "Purku"
    assert row["time_entry_id"] == run["id"]
    assert client.get("/api/timer", headers=w).json()["entry"] is None

    # The timer mark survives the worker's own save, a made-up one does not
    entries = [{"day": e["day"], "hours": e["hours"], "description": e["description"],
                "time_entry_id": e["time_entry_id"]} for e in rep["entries"]]
    entries.append({"day": "Ti", "hours": "1", "description": "Muu", "time_entry_id": 999999})
    saved = client.put(f"/api/reports/{rep['id']}", headers=w, json={"entries": entries}).json()
    assert [e["time_entry_id"] for e in saved["entries"]] == [run["id"], None]

    # A second run the same week goes into the same report; an hourly item is priced
    url = f"/api/projects/{proj['id']}"
    items = client.put(f"{url}/price-items", headers=owner, json={"items": [
        {"name": "Tuntityö", "kind": "hourly", "unit": "h", "price": 40, "children": []},
        {"name": "Laatoitus", "kind": "qty", "unit": "m2", "price": 20, "children": []}], "show_prices": True}).json()
    hourly, qty = items["items"][0]["id"], items["items"][1]["id"]
    client.put(f"{url}/price-workers/{_uid(client, w)}", headers=owner, json={"price_list_id": items["list"]["id"]})
    assert client.post("/api/timer/start", headers=w, json={
        "project_id": proj["id"], "task_kind": "item", "price_item_id": qty}).status_code == 422
    run2 = client.post("/api/timer/start", headers=w, json={
        "project_id": proj["id"], "task_kind": "item", "price_item_id": hourly}).json()
    _shift(run2["id"], start=start)
    # The stop time moved earlier: 2 h after the start
    out2 = client.post("/api/timer/stop", headers=w, json={
        "stopped_at": (start + timedelta(hours=2)).isoformat() + "Z"}).json()
    assert out2["report_id"] == out["report_id"] and out2["hours"] == "2"
    rows = client.get(f"/api/reports/{out['report_id']}", headers=w).json()["entries"]
    assert rows[-1]["item_name"] == "Tuntityö" and rows[-1]["amount"] == 80.0


def test_stop_rules_and_locked_week(client):
    owner, firm, w, proj = _setup(client, "tm2", 1995002)
    run = client.post("/api/timer/start", headers=w, json={"project_id": proj["id"]}).json()
    future = (_now() + timedelta(hours=1)).isoformat() + "Z"
    assert client.post("/api/timer/stop", headers=w, json={"stopped_at": future}).status_code == 422
    early = (_now() - timedelta(hours=1)).isoformat() + "Z"
    assert client.post("/api/timer/stop", headers=w, json={"stopped_at": early}).status_code == 422
    # Nothing tracked yet: no row, the run stays open
    assert client.post("/api/timer/stop", headers=w, json={}).status_code == 422
    _shift(run["id"], start=_now() - timedelta(hours=30))
    assert client.post("/api/timer/stop", headers=w, json={}).status_code == 422  # over 24 h

    _shift(run["id"], start=_now() - timedelta(hours=1))
    first = client.post("/api/timer/stop", headers=w, json={}).json()
    assert client.post(f"/api/reports/{first['report_id']}/submit", headers=w).status_code == 200

    # The week is submitted (locked): the next run makes a new draft
    run = client.post("/api/timer/start", headers=w, json={"project_id": proj["id"]}).json()
    _shift(run["id"], start=_now() - timedelta(hours=1))
    second = client.post("/api/timer/stop", headers=w, json={}).json()
    assert second["report_id"] != first["report_id"]

    # Discard ends the run without a row
    client.post("/api/timer/start", headers=w, json={"project_id": proj["id"]})
    assert client.post("/api/timer/discard", headers=w).status_code == 204
    assert client.post("/api/timer/stop", headers=w, json={}).status_code == 409


def test_past_midnight_stays_on_the_start_day():
    start = datetime(2026, 12, 23, 20, 0)  # Wed 22:00 in Helsinki
    assert svc.start_day(TimeEntry(started_at=start, tz="Europe/Helsinki")) == (2026, 52, "Ke")
    # 23:30 UTC is already Thursday in Helsinki
    assert svc.start_day(TimeEntry(started_at=datetime(2026, 12, 23, 23, 30), tz="Europe/Helsinki"))[2] == "To"


def test_switches_gps_and_live_list(client):
    owner, firm, w, proj = _setup(client, "tm3", 1995003)
    fid = firm["id"]
    other = _person(client, "tm3-x@example.com")
    assert client.post("/api/timer/start", headers=other, json={"project_id": proj["id"]}).status_code == 404

    # GPS is kept only when the project asks for it
    run = client.post("/api/timer/start", headers=w, json={"project_id": proj["id"], "lat": 60.2, "lng": 24.9}).json()
    live = client.get(f"/api/firms/{fid}/timers/live", headers=owner).json()
    assert [(x["id"], x["location"]) for x in live] == [(run["id"], None)]
    assert client.get(f"/api/firms/{fid}/timers/live", headers=w).status_code == 403
    client.post("/api/timer/discard", headers=w)
    client.put(f"/api/timer/projects/{proj['id']}/settings", headers=owner, json={"timer_gps": True})
    client.post("/api/timer/start", headers=w, json={"project_id": proj["id"], "lat": 60.2, "lng": 24.9})
    live = client.get(f"/api/firms/{fid}/timers/live", headers=owner).json()
    assert live[0]["location"] == {"lat": 60.2, "lng": 24.9} and live[0]["worker"].startswith("Testi")
    client.post("/api/timer/discard", headers=w)

    # The firm switches the timer off: no project, no start
    assert client.put(f"/api/firms/{fid}/timer", headers=w, json={"timer_enabled": False}).status_code == 403
    assert client.put(f"/api/firms/{fid}/timer", headers=owner, json={"timer_enabled": False}).json()["timer_enabled"] is False
    assert proj["id"] not in [p["id"] for p in client.get("/api/timer", headers=w).json()["projects"]]
    assert client.post("/api/timer/start", headers=w, json={"project_id": proj["id"]}).status_code == 403
    client.put(f"/api/firms/{fid}/timer", headers=owner, json={"timer_enabled": True})

    # The admin switches it off for the whole app; a running run can still stop
    run = client.post("/api/timer/start", headers=w, json={"project_id": proj["id"]}).json()
    with TestingSessionLocal() as db:
        app_settings.update(db, {"time_tracking_enabled": False})
        db.commit()
    try:
        state = client.get("/api/timer", headers=w).json()
        assert state["enabled"] is False and state["projects"] == [] and state["entry"]["id"] == run["id"]
        assert client.get("/api/app-config").json()["time_tracking_enabled"] is False
        _shift(run["id"], start=_now() - timedelta(hours=1))
        assert client.post("/api/timer/stop", headers=w, json={}).status_code == 200
        assert client.post("/api/timer/start", headers=w, json={"project_id": proj["id"]}).status_code == 403
    finally:
        with TestingSessionLocal() as db:
            app_settings.update(db, {"time_tracking_enabled": True})
            db.commit()


def test_personal_project_and_work_code(client):
    me = _person(client, "tm4-me@example.com")
    proj = client.post("/api/projects", headers=me, json={"name": "Oma"}).json()
    code = client.post("/api/workcodes", headers=me, json={"code": 77, "description": "Siivous"})
    assert code.status_code == 201, code.text
    assert client.post("/api/timer/start", headers=me, json={
        "project_id": proj["id"], "task_kind": "code", "work_code": 12345}).status_code == 422
    run = client.post("/api/timer/start", headers=me, json={
        "project_id": proj["id"], "task_kind": "code", "work_code": 77, "tz": "Mars/Base"})
    assert run.status_code == 422  # unknown zone
    run = client.post("/api/timer/start", headers=me, json={
        "project_id": proj["id"], "task_kind": "code", "work_code": 77}).json()
    _shift(run["id"], start=_now() - timedelta(minutes=45))
    out = client.post("/api/timer/stop", headers=me, json={}).json()
    row = client.get(f"/api/reports/{out['report_id']}", headers=me).json()["entries"][0]
    assert row["work_code"] == 77 and row["hours"] == "0.75"
    # Deleting the account takes the runs with it
    uid = _uid(client, me)
    assert client.post("/api/me/delete", headers=me, json={"password": "salasana321"}).status_code == 204
    with TestingSessionLocal() as db:
        assert db.query(TimeEntry).filter(TimeEntry.user_id == uid).count() == 0


def test_reminders_and_push(client, monkeypatch):
    from app.jobs import timer_reminders as job
    from app.models.time_entry import PushSubscription
    from app.services import push

    owner, firm, w, proj = _setup(client, "tm5", 1995005)
    wid = _uid(client, w)
    client.put(f"/api/timer/projects/{proj['id']}/settings", headers=owner,
               json={"remind_start": "07:30", "remind_stop": "16:00", "remind_days": [1, 2, 3, 4, 5]})

    # The phone subscribes; pushes are captured instead of sent
    assert client.post("/api/push/subscribe", headers=w, json={
        "endpoint": "https://push.example.com/abc", "keys": {"p256dh": "k", "auth": "a"}, "lang": "en"}).status_code == 204
    pushed = []
    monkeypatch.setattr(push, "configured", lambda: True)
    monkeypatch.setattr(push, "_send", lambda sub, payload: pushed.append((sub.user_id, payload)) or None)

    def at(hh, mm, day=21):  # Mon 21.12.2027 in Helsinki is UTC+2
        return datetime(2027, 12, day, hh - 2, mm)

    def mine(now):
        with TestingSessionLocal() as db:
            return [s for s in job.run(db, now) if s[0] == wid]

    assert mine(at(7, 0)) == []                     # before the start time
    assert mine(at(7, 35)) == [(wid, "start")]
    assert pushed[-1][1]["title"] == "Timer not running" and "Työmaa" in pushed[-1][1]["body"]
    assert mine(at(7, 40)) == []                    # once a day
    assert mine(at(7, 35, day=25)) == []            # Saturday: not a reminder day
    assert mine(at(11, 0, day=22)) == []            # over 3 h late: not sent

    # A run started on Wednesday morning: no start reminder; the stop one after 16:00
    run = client.post("/api/timer/start", headers=w, json={"project_id": proj["id"]}).json()
    _shift(run["id"], start=at(7, 0, day=23))
    assert mine(at(7, 35, day=23)) == []
    assert mine(at(15, 0, day=23)) == []
    assert mine(at(16, 5, day=23)) == [(wid, "stop")]
    kinds = [n["type"] for n in client.get("/api/notifications", headers=w).json()]
    assert "timer_start" in kinds and "timer_stop" in kinds

    # A dead subscription is removed
    monkeypatch.setattr(push, "_send", lambda sub, payload: 410)
    with TestingSessionLocal() as db:
        push.send(db, wid, job._texts("stop", "X"))
        db.commit()
        assert db.query(PushSubscription).filter(PushSubscription.user_id == wid).count() == 0
    client.post("/api/timer/discard", headers=w)
