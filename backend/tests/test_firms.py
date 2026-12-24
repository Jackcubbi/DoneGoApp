"""Firms: creation, members, invites, join codes, notifications, reviews and sites."""
from tests.test_account import _login


def _ytunnus(base: int) -> str:
    """A valid Finnish business ID built from a 7-digit number."""
    while True:
        digits = f"{base:07d}"
        r = sum(int(d) * w for d, w in zip(digits, (7, 9, 10, 5, 8, 4, 2))) % 11
        if r != 1:
            return f"{digits}-{0 if r == 0 else 11 - r}"
        base += 1


def _person(client, email, role="employee", name="Testi"):
    resp = client.post("/api/register", json={
        "name": name, "surname": "Henkilö", "email": email, "password": "salasana321", "role": role,
    })
    assert resp.status_code == 201, resp.text
    return _login(client, email, "salasana321")


def _uid(client, h):
    return client.get("/api/me", headers=h).json()["id"]


def _firm(client, h, name="Rakennus Oy", base=1234560):
    resp = client.post("/api/firms", headers=h, json={"name": name, "business_id": _ytunnus(base)})
    assert resp.status_code == 201, resp.text
    return resp.json()


def _count(client, h):
    return client.get("/api/notifications/count", headers=h).json()["count"]


def test_only_company_or_sole_trader_creates_one_firm(client):
    worker = _person(client, "f1-worker@example.com")
    assert client.post("/api/firms", headers=worker, json={"name": "X"}).status_code == 403
    assert client.get("/api/firms/mine", headers=worker).json()["can_create"] is False

    owner = _person(client, "f1-owner@example.com", role="company")
    assert client.get("/api/firms/mine", headers=owner).json()["can_create"] is True
    firm = _firm(client, owner, base=1000001)
    assert firm["my_role"] == "owner" and firm["member_count"] == 1 and len(firm["invite_code"]) == 10
    assert client.post("/api/firms", headers=owner, json={"name": "Toinen"}).status_code == 409

    other = _person(client, "f1-other@example.com", role="self_employed")
    resp = client.post("/api/firms", headers=other, json={"name": "Kopio", "business_id": firm["business_id"]})
    assert resp.status_code == 409
    assert client.post("/api/firms", headers=other, json={"name": "Väärä", "business_id": "1234567-2"}).status_code == 422


def test_join_code_request_and_approval(client):
    owner = _person(client, "f2-owner@example.com", role="company")
    firm = _firm(client, owner, base=1000101)
    worker = _person(client, "f2-worker@example.com")
    code = firm["invite_code"]

    assert client.get(f"/api/firms/join/{code.lower()}", headers=worker).json()["name"] == "Rakennus Oy"
    assert client.post(f"/api/firms/join/{code}", headers=worker).json()["status"] == "pending"
    assert _count(client, owner) == 1
    # Pending members see nothing of the firm yet
    assert client.get(f"/api/firms/{firm['id']}", headers=worker).status_code == 404

    members = client.get(f"/api/firms/{firm['id']}/members", headers=owner).json()["members"]
    pending = [m for m in members if m["status"] == "pending"]
    assert len(pending) == 1 and pending[0]["email"] == "f2-worker@example.com"
    wid = pending[0]["user_id"]
    assert client.post(f"/api/firms/{firm['id']}/members/{wid}/approve", headers=owner).status_code == 200
    assert _count(client, worker) == 1
    mine = client.get("/api/firms/mine", headers=worker).json()["firms"]
    assert mine[0]["my_role"] == "worker" and "invite_code" not in mine[0]
    # Workers can't manage
    assert client.get(f"/api/firms/{firm['id']}/members", headers=worker).status_code == 403

    # A new code stops the old one; a closed link refuses new requests
    new = client.post(f"/api/firms/{firm['id']}/invite-code/rotate", headers=owner).json()["invite_code"]
    late = _person(client, "f2-late@example.com")
    assert client.post(f"/api/firms/join/{code}", headers=late).status_code == 404
    client.put(f"/api/firms/{firm['id']}/join-open", headers=owner, json={"join_open": False})
    assert client.post(f"/api/firms/join/{new}", headers=late).status_code == 403


def test_email_invite_existing_and_new_account(client):
    owner = _person(client, "f3-owner@example.com", role="company")
    firm = _firm(client, owner, base=1000201)
    existing = _person(client, "f3-existing@example.com")
    resp = client.post(f"/api/firms/{firm['id']}/invites", headers=owner, json={"email": "F3-Existing@example.com"})
    assert resp.status_code == 201 and resp.json()["has_account"] is True
    assert _count(client, existing) == 1
    inv = client.get("/api/firms/mine", headers=existing).json()["invites"][0]
    assert inv["org"]["name"] == "Rakennus Oy"
    joined = client.post(f"/api/firms/invites/{inv['id']}/accept", headers=existing).json()
    assert joined["my_status"] == "active"
    assert client.post(f"/api/firms/{firm['id']}/invites", headers=owner,
                       json={"email": "f3-existing@example.com"}).status_code == 409

    # Invite waits for someone who registers later
    r = client.post(f"/api/firms/{firm['id']}/invites", headers=owner, json={"email": "f3-later@example.com"})
    assert r.json()["has_account"] is False
    later = _person(client, "f3-later@example.com")
    assert _count(client, later) == 1
    inv = client.get("/api/firms/mine", headers=later).json()["invites"][0]
    assert client.post(f"/api/firms/invites/{inv['id']}/decline", headers=later).status_code == 204
    assert client.get("/api/firms/mine", headers=later).json()["invites"] == []
    # Someone else can't accept another person's invite
    other = _person(client, "f3-other@example.com")
    assert client.post(f"/api/firms/invites/{inv['id']}/accept", headers=other).status_code == 404


def test_roles_remove_leave_transfer_and_delete(client):
    owner = _person(client, "f4-owner@example.com", role="company")
    firm = _firm(client, owner, base=1000301)
    fid = firm["id"]
    mgr = _person(client, "f4-mgr@example.com")
    wrk = _person(client, "f4-wrk@example.com")
    for h, email in ((mgr, "f4-mgr@example.com"), (wrk, "f4-wrk@example.com")):
        client.post(f"/api/firms/{fid}/invites", headers=owner, json={"email": email})
        inv = client.get("/api/firms/mine", headers=h).json()["invites"][0]
        client.post(f"/api/firms/invites/{inv['id']}/accept", headers=h)
    mgr_id, wrk_id = _uid(client, mgr), _uid(client, wrk)

    # Only the owner runs the firm: no manager role, workers can't manage
    assert client.put(f"/api/firms/{fid}/members/{mgr_id}/role", headers=owner, json={"role": "manager"}).status_code == 422
    assert client.post(f"/api/firms/{fid}/invites", headers=owner,
                       json={"email": "x@example.com", "role": "manager"}).status_code == 422
    assert client.delete(f"/api/firms/{fid}/members/{wrk_id}", headers=mgr).status_code == 403
    assert client.delete(f"/api/firms/{fid}/members/{wrk_id}", headers=owner).status_code == 204
    assert client.get(f"/api/firms/{fid}", headers=wrk).status_code == 404
    assert client.delete(f"/api/firms/{fid}/members/{_uid(client, owner)}", headers=owner).status_code == 400

    # The owner can't leave or delete the account while owning the firm
    assert client.post(f"/api/firms/{fid}/leave", headers=owner).status_code == 400
    assert client.post("/api/me/delete", headers=owner, json={"password": "salasana321"}).status_code == 409

    # Ownership goes only to a Yritys/Toiminimi account; the old owner becomes a worker and can leave
    assert client.post(f"/api/firms/{fid}/transfer", headers=owner, json={"user_id": mgr_id}).status_code == 409
    heir = _person(client, "f4-heir@example.com", role="self_employed")
    client.post(f"/api/firms/{fid}/invites", headers=owner, json={"email": "f4-heir@example.com"})
    inv = client.get("/api/firms/mine", headers=heir).json()["invites"][0]
    client.post(f"/api/firms/invites/{inv['id']}/accept", headers=heir)
    resp = client.post(f"/api/firms/{fid}/transfer", headers=owner, json={"user_id": _uid(client, heir)})
    assert resp.status_code == 200 and resp.json()["my_role"] == "worker"
    assert client.post(f"/api/firms/{fid}/leave", headers=owner).status_code == 204
    assert client.delete(f"/api/firms/{fid}", headers=owner).status_code == 404
    assert client.delete(f"/api/firms/{fid}", headers=heir).status_code == 204
    assert client.get("/api/firms/mine", headers=heir).json()["firms"] == []


def test_notifications_read(client):
    owner = _person(client, "f5-owner@example.com", role="company")
    firm = _firm(client, owner, base=1000401)
    for i in range(3):
        h = _person(client, f"f5-w{i}@example.com")
        client.post(f"/api/firms/join/{firm['invite_code']}", headers=h)
    items = client.get("/api/notifications", headers=owner).json()
    assert len(items) == 3 and items[0]["type"] == "join_request" and items[0]["data"]["org"] == "Rakennus Oy"
    client.post("/api/notifications/read", headers=owner, json={"ids": [items[0]["id"]]})
    assert _count(client, owner) == 2
    client.post("/api/notifications/read", headers=owner, json={})
    assert _count(client, owner) == 0


ENTRIES = [{"day": "Ma", "hours": "8", "area": "20", "work_code": 1},
           {"day": "Ti", "hours": "7,5", "area": "10", "work_code": 2}]


def _join(client, owner, firm, h, email):
    client.post(f"/api/firms/{firm['id']}/invites", headers=owner, json={"email": email})
    inv = client.get("/api/firms/mine", headers=h).json()["invites"][0]
    assert client.post(f"/api/firms/invites/{inv['id']}/accept", headers=h).status_code == 200


def _report(client, h, project_id, week=10):
    resp = client.post("/api/reports", headers=h, json={
        "week_number": week, "year": 2026, "status": "saved", "project_id": project_id, "entries": ENTRIES,
    })
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_firm_project_submit_review(client):
    owner = _person(client, "f6-owner@example.com", role="company")
    firm = _firm(client, owner, base=1000501)
    fid = firm["id"]
    w = _person(client, "f6-w@example.com")
    _join(client, owner, firm, w, "f6-w@example.com")
    wid = _uid(client, w)
    private = client.post("/api/projects", headers=w, json={"name": "Oma"}).json()
    _report(client, w, private["id"], week=9)

    proj = client.post(f"/api/firms/{fid}/projects", headers=owner,
                       json={"name": "Työmaa A", "hour_price": 40, "m2_price": 5}).json()
    # Not assigned: no access
    assert all(p["id"] != proj["id"] for p in client.get("/api/projects", headers=w).json())
    assert client.post("/api/reports", headers=w, json={
        "week_number": 10, "year": 2026, "project_id": proj["id"], "entries": ENTRIES}).status_code == 404

    client.put(f"/api/firms/{fid}/projects/{proj['id']}/members", headers=owner, json={"user_ids": [wid, 99999]})
    seen = [p for p in client.get("/api/projects", headers=w).json() if p["id"] == proj["id"]][0]
    assert seen["org"]["name"] == "Rakennus Oy" and seen["can_manage"] is False
    assert seen["hour_price"] is None and seen["m2_price"] is None
    assert client.put(f"/api/projects/{proj['id']}", headers=w, json={"name": "X"}).status_code == 404
    assert client.get("/api/stats/summary", headers=w).json()["total_earnings"] == 0

    rep = _report(client, w, proj["id"])
    # Drafts and private reports are invisible to the firm
    assert client.get(f"/api/firms/{fid}/reports", headers=owner).json()["total"] == 0
    assert client.get(f"/api/firms/{fid}/reports/{rep['id']}", headers=owner).status_code == 404

    sub = client.post(f"/api/reports/{rep['id']}/submit", headers=w).json()
    assert sub["review_status"] == "submitted" and sub["worker_name"] == "Testi Henkilö"
    assert client.put(f"/api/reports/{rep['id']}", headers=w, json={"entries": ENTRIES}).status_code == 409
    assert client.delete(f"/api/reports/{rep['id']}", headers=w).status_code == 409
    inbox = client.get(f"/api/firms/{fid}/reports", headers=owner).json()
    assert inbox["total"] == 1 and inbox["items"][0]["hours"] == 15.5 and inbox["items"][0]["area"] == 30

    back = client.post(f"/api/firms/{fid}/reports/{rep['id']}/return", headers=owner, json={"comment": "Tiistai?"})
    assert back.json()["review_status"] == "returned"
    mine = client.get(f"/api/reports/{rep['id']}", headers=w).json()
    assert mine["review_comment"] == "Tiistai?"
    assert client.put(f"/api/reports/{rep['id']}", headers=w, json={"entries": ENTRIES}).status_code == 200
    client.post(f"/api/reports/{rep['id']}/submit", headers=w)
    ok = client.post(f"/api/firms/{fid}/reports/{rep['id']}/approve", headers=owner).json()
    assert ok["review_status"] == "approved" and ok["review_comment"] is None
    pdf = client.get(f"/api/firms/{fid}/reports/{rep['id']}/pdf", headers=owner)
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"

    summary = client.get(f"/api/firms/{fid}/summary?year=2026&week=10", headers=owner).json()
    assert summary["hours"] == 15.5 and summary["rows"][0]["worker"] == "Testi Henkilö"
    csv = client.get(f"/api/firms/{fid}/summary?year=2026&week=10&format=csv", headers=owner)
    assert "Työmaa A;Testi Henkilö;15,5;30,0;1" in csv.text

    # Another firm can't see it
    other = _person(client, "f6-other@example.com", role="company")
    ofirm = _firm(client, other, name="Muu Oy", base=1000601)
    assert client.get(f"/api/firms/{ofirm['id']}/reports/{rep['id']}", headers=other).status_code == 404
    assert client.get(f"/api/firms/{fid}/reports", headers=other).status_code == 404

    # Removed from the firm: project gone from the list, approved report stays with the firm
    client.delete(f"/api/firms/{fid}/members/{wid}", headers=owner)
    assert all(p["id"] != proj["id"] for p in client.get("/api/projects", headers=w).json())
    assert client.get(f"/api/firms/{fid}/reports", headers=owner).json()["total"] == 1


def test_subcontracting_chain(client):
    main_h = _person(client, "f7-main@example.com", role="company")
    main = _firm(client, main_h, name="Pääurakka Oy", base=1000701)
    sub_h = _person(client, "f7-sub@example.com", role="self_employed")
    sub = _firm(client, sub_h, name="Aliurakka Tmi", base=1000801)
    w = _person(client, "f7-w@example.com")
    _join(client, sub_h, sub, w, "f7-w@example.com")

    site = client.post(f"/api/firms/{main['id']}/projects", headers=main_h,
                       json={"name": "Kauppakeskus", "address": "Katu 1", "hour_price": 55}).json()
    url = f"/api/firms/{main['id']}/projects/{site['id']}/subcontractors"
    assert client.post(url, headers=main_h, json={"business_id": main["business_id"]}).status_code == 400
    assert client.post(url, headers=main_h, json={"business_id": _ytunnus(1999990)}).status_code == 404
    link = client.post(url, headers=main_h, json={"business_id": sub["business_id"]}).json()
    assert client.post(url, headers=main_h, json={"business_id": sub["business_id"]}).status_code == 409
    assert _count(client, sub_h) >= 1

    as_sub = client.get(f"/api/firms/{sub['id']}/sites", headers=sub_h).json()["as_sub"]
    assert as_sub[0]["main_org"]["name"] == "Pääurakka Oy" and as_sub[0]["status"] == "invited"
    acc = client.post(f"/api/firms/{sub['id']}/sites/{link['link_id']}/accept", headers=sub_h).json()
    child_id = acc["child_project_id"]
    child = [p for p in client.get(f"/api/firms/{sub['id']}/projects", headers=sub_h).json() if p["id"] == child_id][0]
    assert child["name"] == "Kauppakeskus" and child["hour_price"] is None and child["general_company"] == "PÄÄURAKKA OY"

    client.put(f"/api/firms/{sub['id']}/projects/{child_id}/members", headers=sub_h,
               json={"user_ids": [_uid(client, w)]})
    rep = _report(client, w, child_id, week=11)
    client.post(f"/api/reports/{rep['id']}/submit", headers=w)
    fwd = f"/api/firms/{sub['id']}/reports/{rep['id']}/forward"
    assert client.post(fwd, headers=sub_h).status_code == 409  # approve first
    client.post(f"/api/firms/{sub['id']}/reports/{rep['id']}/approve", headers=sub_h)
    assert client.post(fwd, headers=sub_h).json()["contractor_status"] == "forwarded"

    inc = client.get(f"/api/firms/{main['id']}/incoming", headers=main_h).json()
    assert inc["total"] == 1 and inc["items"][0]["sub"]["name"] == "Aliurakka Tmi"
    assert inc["items"][0]["project"]["name"] == "Kauppakeskus" and inc["items"][0]["hours"] == 15.5
    detail = client.get(f"/api/firms/{main['id']}/incoming/{rep['id']}", headers=main_h).json()
    assert "hour_price" not in str(detail) and detail["worker"]["name"] == "Testi Henkilö"
    # Main contractor can't use the subcontractor's own review routes
    assert client.get(f"/api/firms/{main['id']}/reports/{rep['id']}", headers=main_h).status_code == 404

    # Return -> sub returns to worker -> fixed -> approved -> forwarded -> accepted
    r = client.post(f"/api/firms/{main['id']}/incoming/{rep['id']}/return", headers=main_h, json={"comment": "m² puuttuu"})
    assert r.json()["contractor_status"] == "returned"
    assert client.post(f"/api/firms/{sub['id']}/reports/{rep['id']}/return", headers=sub_h, json={}).status_code == 200
    client.put(f"/api/reports/{rep['id']}", headers=w, json={"entries": ENTRIES})
    client.post(f"/api/reports/{rep['id']}/submit", headers=w)
    client.post(f"/api/firms/{sub['id']}/reports/{rep['id']}/approve", headers=sub_h)
    client.post(fwd, headers=sub_h)
    done = client.post(f"/api/firms/{main['id']}/incoming/{rep['id']}/accept", headers=main_h).json()
    assert done["contractor_status"] == "accepted" and done["contractor_comment"] is None
    assert client.post(f"/api/firms/{sub['id']}/reports/{rep['id']}/return", headers=sub_h, json={}).status_code == 409

    # A third firm sees nothing
    third_h = _person(client, "f7-third@example.com", role="company")
    third = _firm(client, third_h, name="Kolmas Oy", base=1700001)
    assert client.get(f"/api/firms/{third['id']}/incoming/{rep['id']}", headers=third_h).status_code == 404
    assert client.post(f"/api/firms/{third['id']}/sites/{link['link_id']}/accept", headers=third_h).status_code == 404

    sites = client.get(f"/api/firms/{main['id']}/sites", headers=main_h).json()["as_main"]
    assert sites[0]["subs"][0]["org"]["name"] == "Aliurakka Tmi" and sites[0]["subs"][0]["status"] == "active"


def test_deleted_worker_keeps_approved_firm_reports(client):
    owner = _person(client, "f8-owner@example.com", role="company")
    firm = _firm(client, owner, base=1720001)
    w = _person(client, "f8-w@example.com", name="Poistuva")
    _join(client, owner, firm, w, "f8-w@example.com")
    proj = client.post(f"/api/firms/{firm['id']}/projects", headers=owner, json={"name": "B"}).json()
    client.put(f"/api/firms/{firm['id']}/projects/{proj['id']}/members", headers=owner,
               json={"user_ids": [_uid(client, w)]})
    approved = _report(client, w, proj["id"], week=12)
    client.post(f"/api/reports/{approved['id']}/submit", headers=w)
    client.post(f"/api/firms/{firm['id']}/reports/{approved['id']}/approve", headers=owner)
    pending = _report(client, w, proj["id"], week=13)
    client.post(f"/api/reports/{pending['id']}/submit", headers=w)

    assert client.post("/api/me/delete", headers=w, json={"password": "salasana321"}).status_code == 204
    items = client.get(f"/api/firms/{firm['id']}/reports", headers=owner).json()["items"]
    assert [i["id"] for i in items] == [approved["id"]]
    assert items[0]["worker"] == {"id": None, "name": "Poistuva Henkilö"}
    assert client.get(f"/api/firms/{firm['id']}/reports/{approved['id']}/pdf", headers=owner).status_code == 200


def test_firm_search_and_join_at_signup(client):
    from app.services import ratelimit
    ratelimit.reset()
    owner = _person(client, "f9-owner@example.com", role="company")
    firm = _firm(client, owner, name="Laatoitus Virtanen Oy", base=2410001)
    closed_owner = _person(client, "f9-closed@example.com", role="self_employed")
    closed = _firm(client, closed_owner, name="Laatoitus Suljettu", base=2420001)
    client.put(f"/api/firms/{closed['id']}/join-open", headers=closed_owner, json={"join_open": False})

    # Public search: no sign-in, at least 2 characters, closed firms hidden, only public fields
    assert client.get("/api/firms/search", params={"q": "L"}).json() == []
    found = client.get("/api/firms/search", params={"q": "laatoitus"}).json()
    assert [f["name"] for f in found] == ["Laatoitus Virtanen Oy"]
    assert set(found[0]) == {"id", "name", "business_id"}
    by_id = client.get("/api/firms/search", params={"q": firm["business_id"][:5]}).json()
    assert [f["id"] for f in by_id] == [firm["id"]]
    assert client.get("/api/firms/search", params={"q": "%%"}).json() == []

    # Sign up as an employee with a join request
    resp = client.post("/api/register", json={
        "name": "Ville", "surname": "Virtanen", "email": "f9-worker@example.com", "password": "salasana321",
        "role": "employee", "join_org_id": firm["id"],
    })
    assert resp.status_code == 201
    worker = _login(client, "f9-worker@example.com", "salasana321")
    mine = client.get("/api/firms/mine", headers=worker).json()["firms"]
    assert [(f["id"], f["my_status"]) for f in mine] == [(firm["id"], "pending")]
    assert _count(client, owner) == 1
    members = client.get(f"/api/firms/{firm['id']}/members", headers=owner).json()["members"]
    assert any(m["status"] == "pending" and m["name"] == "Ville Virtanen" for m in members)

    # A company account's join_org_id is ignored; a closed firm is skipped but sign-up succeeds
    client.post("/api/register", json={
        "name": "Yri", "surname": "Tys", "email": "f9-company@example.com", "password": "salasana321",
        "role": "company", "join_org_id": firm["id"],
    })
    company = _login(client, "f9-company@example.com", "salasana321")
    assert client.get("/api/firms/mine", headers=company).json()["firms"] == []
    resp = client.post("/api/register", json={
        "name": "Fre", "surname": "Lancer", "email": "f9-free@example.com", "password": "salasana321",
        "role": "freelancer", "join_org_id": closed["id"],
    })
    assert resp.status_code == 201
    free = _login(client, "f9-free@example.com", "salasana321")
    assert client.get("/api/firms/mine", headers=free).json()["firms"] == []

    # Request from Settings: closed -> 403, open -> pending, again -> same status
    assert client.post(f"/api/firms/{closed['id']}/request", headers=free).status_code == 403
    assert client.post("/api/firms/999999/request", headers=free).status_code == 404
    assert client.post(f"/api/firms/{firm['id']}/request", headers=free).json()["status"] == "pending"
    assert client.post(f"/api/firms/{firm['id']}/request", headers=free).json()["status"] == "pending"


def test_firm_search_rate_limit(client):
    from app.services import ratelimit
    ratelimit.reset()
    for _ in range(60):
        assert client.get("/api/firms/search", params={"q": "ab"}).status_code == 200
    assert client.get("/api/firms/search", params={"q": "ab"}).status_code == 429
    ratelimit.reset()


def test_people_search_and_invite_by_user(client):
    from app.services import ratelimit
    ratelimit.reset()
    owner = _person(client, "f10-owner@example.com", role="company")
    firm = _firm(client, owner, base=2430001)
    ville = _person(client, "ville.f10@example.com", name="Kalervo")
    _person(client, "vilma.f10@example.com", role="company", name="Kalle")      # company: not findable
    hidden = _person(client, "vilho.f10@example.com", role="freelancer", name="Kalevi")
    client.patch("/api/me", headers=hidden, json={"discoverable": False})
    assert client.get("/api/me", headers=hidden).json()["discoverable"] is False
    stranger = _person(client, "f10-stranger@example.com", role="company")
    _firm(client, stranger, name="Muu Oy", base=2440001)

    found = client.get(f"/api/firms/{firm['id']}/people", params={"q": "kal"}, headers=owner).json()
    assert [p["name"] for p in found] == ["Kalervo Henkilö"]
    assert found[0]["email_masked"] == "v***@example.com" and found[0]["invited"] is False
    assert "email" not in found[0]
    assert client.get(f"/api/firms/{firm['id']}/people", params={"q": "k"}, headers=owner).json() == []
    assert client.get(f"/api/firms/{firm['id']}/people", params={"q": "kal"}, headers=stranger).status_code == 404

    # Invite the picked person: masked in the reply and in the firm's invite list
    resp = client.post(f"/api/firms/{firm['id']}/invites", headers=owner, json={"user_id": found[0]["id"]})
    assert resp.status_code == 201
    assert resp.json()["email"] == "v***@example.com" and resp.json()["name"] == "Kalervo Henkilö"
    invites = client.get(f"/api/firms/{firm['id']}/members", headers=owner).json()["invites"]
    assert invites[0]["email"] == "v***@example.com"
    assert client.get(f"/api/firms/{firm['id']}/people", params={"q": "kal"}, headers=owner).json()[0]["invited"]
    hidden_id = _uid(client, hidden)
    assert client.post(f"/api/firms/{firm['id']}/invites", headers=owner, json={"user_id": hidden_id}).status_code == 404
    assert client.post(f"/api/firms/{firm['id']}/invites", headers=owner, json={}).status_code == 422

    # The person accepts and becomes an active member; a worker can't search
    assert _count(client, ville) == 1
    inv = client.get("/api/firms/mine", headers=ville).json()["invites"][0]
    client.post(f"/api/firms/invites/{inv['id']}/accept", headers=ville)
    assert client.get("/api/firms/mine", headers=ville).json()["firms"][0]["my_status"] == "active"
    assert client.get(f"/api/firms/{firm['id']}/people", params={"q": "kal"}, headers=ville).status_code == 403
    assert client.get(f"/api/firms/{firm['id']}/people", params={"q": "kal"}, headers=owner).json() == []

    ratelimit.reset()
    for _ in range(60):
        client.get(f"/api/firms/{firm['id']}/people", params={"q": "xx"}, headers=owner)
    assert client.get(f"/api/firms/{firm['id']}/people", params={"q": "xx"}, headers=owner).status_code == 429
    ratelimit.reset()


def test_company_details_create_and_sync_firm(client):
    from app.services import ratelimit
    ratelimit.reset()
    # A Yritys account saving company details gets a searchable firm automatically
    owner = _person(client, "f11-owner@example.com", role="company")
    assert client.get("/api/firms/mine", headers=owner).json()["firms"] == []
    bid = _ytunnus(2510001)
    client.patch("/api/me", headers=owner, json={"company_name": "Qx-R Group Oy", "business_id": bid})
    mine = client.get("/api/firms/mine", headers=owner).json()
    assert [(f["name"], f["business_id"], f["my_role"]) for f in mine["firms"]] == [("Qx-R Group Oy", bid, "owner")]
    assert mine["can_create"] is False
    found = client.get("/api/firms/search", params={"q": "qx-r"}).json()
    assert [f["name"] for f in found] == ["Qx-R Group Oy"]

    # Profile edits update the same firm; firm edits update the profile
    client.patch("/api/me", headers=owner, json={"company_name": "Qx-R Rakennus Oy"})
    firm_id = mine["firms"][0]["id"]
    assert client.get(f"/api/firms/{firm_id}", headers=owner).json()["name"] == "Qx-R Rakennus Oy"
    client.put(f"/api/firms/{firm_id}", headers=owner, json={"name": "Qx-R Oy", "business_id": bid})
    assert client.get("/api/me", headers=owner).json()["company_name"] == "Qx-R Oy"
    assert len(client.get("/api/firms/mine", headers=owner).json()["firms"]) == 1

    # Someone else using the same Y-tunnus gets no firm; an employee gets none either
    copy = _person(client, "f11-copy@example.com", role="self_employed")
    client.patch("/api/me", headers=copy, json={"company_name": "Kopio Oy", "business_id": bid})
    assert client.get("/api/firms/mine", headers=copy).json()["firms"] == []
    worker = _person(client, "f11-worker@example.com")
    client.patch("/api/me", headers=worker, json={"company_name": "Ei firmaa"})
    assert client.get("/api/firms/mine", headers=worker).json()["firms"] == []


def test_backfill_creates_missing_firms(client):
    from tests.conftest import TestingSessionLocal as SessionLocal
    from app.models.firm import Organization
    from app.models.user import User
    from app.services.firm_sync import backfill_firms

    h = _person(client, "f12-owner@example.com", role="company")
    uid = _uid(client, h)
    with SessionLocal() as db:  # company details saved before automatic firms existed
        db.get(User, uid).company_name = "Vanha Yritys Oy"
        db.commit()
        assert db.query(Organization).filter(Organization.owner_id == uid).first() is None
        assert backfill_firms(db) >= 1
        assert db.query(Organization).filter(Organization.owner_id == uid).one().name == "Vanha Yritys Oy"
        assert backfill_firms(db) == 0  # nothing left to do


def test_role_change_keeps_or_creates_firm(client):
    from app.services import ratelimit
    ratelimit.reset()
    pw = "salasana321"
    # A firm owner switching to a worker role keeps the firm and stays its owner
    owner = _person(client, "f13-owner@example.com", role="company")
    client.patch("/api/me", headers=owner, json={"company_name": "Rooli Oy", "business_id": _ytunnus(2520001)})
    assert client.post("/api/me/role", headers=owner, json={"role": "employee", "password": pw}).status_code == 200
    mine = client.get("/api/firms/mine", headers=owner).json()
    assert [(f["name"], f["my_role"]) for f in mine["firms"]] == [("Rooli Oy", "owner")]
    assert mine["can_create"] is False
    # Switching back does not make a second firm
    client.post("/api/me/role", headers=owner, json={"role": "company", "password": pw, "accept_liability": True})
    assert len(client.get("/api/firms/mine", headers=owner).json()["firms"]) == 1

    # A worker with a company name becomes Toiminimi: the firm is created then
    worker = _person(client, "f13-worker@example.com")
    client.patch("/api/me", headers=worker, json={"company_name": "Uusi Toiminimi"})
    assert client.get("/api/firms/mine", headers=worker).json()["firms"] == []
    client.post("/api/me/role", headers=worker, json={"role": "self_employed", "password": pw, "accept_liability": True})
    firms = client.get("/api/firms/mine", headers=worker).json()["firms"]
    assert [(f["name"], f["my_role"]) for f in firms] == [("Uusi Toiminimi", "owner")]


def test_firm_paused_while_owner_has_worker_role(client):
    from app.services import ratelimit
    ratelimit.reset()
    pw = "salasana321"
    owner = _person(client, "f14-owner@example.com", role="company")
    client.patch("/api/me", headers=owner, json={"company_name": "Tauko Qz Oy", "business_id": _ytunnus(2530001)})
    fid = client.get("/api/firms/mine", headers=owner).json()["firms"][0]["id"]
    code = client.get(f"/api/firms/{fid}", headers=owner).json()["invite_code"]
    worker = _person(client, "f14-worker@example.com")
    client.post(f"/api/firms/{fid}/invites", headers=owner, json={"email": "f14-worker@example.com"})
    inv = client.get("/api/firms/mine", headers=worker).json()["invites"][0]
    client.post(f"/api/firms/invites/{inv['id']}/accept", headers=worker)
    proj = client.post(f"/api/firms/{fid}/projects", headers=owner, json={"name": "Tauko-työmaa"}).json()
    client.put(f"/api/firms/{fid}/projects/{proj['id']}/members", headers=owner, json={"user_ids": [_uid(client, worker)]})
    week = {"project_id": proj["id"], "week_number": 10, "year": 2026, "entries": [{"day": "Ma", "hours": "8"}]}
    rep = client.post("/api/reports", headers=worker, json=week)
    assert rep.status_code == 201, rep.text

    # Owner switches to Työntekijä: the firm pauses
    client.post("/api/me/role", headers=owner, json={"role": "employee", "password": pw})
    mine = client.get("/api/firms/mine", headers=owner).json()["firms"]
    assert mine[0]["paused"] is True and mine[0]["my_role"] == "owner"
    assert client.get(f"/api/firms/{fid}", headers=owner).status_code == 403
    assert client.get(f"/api/firms/{fid}/members", headers=owner).status_code == 403
    assert client.get("/api/firms/search", params={"q": "tauko qz"}).json() == []
    other = _person(client, "f14-other@example.com")
    assert client.post(f"/api/firms/join/{code}", headers=other).status_code == 403
    assert proj["id"] not in {p["id"] for p in client.get("/api/projects", headers=owner).json()}
    # Members keep their data but can't report to it
    projects = {p["id"]: p for p in client.get("/api/projects", headers=worker).json()}
    assert projects[proj["id"]]["paused"] is True
    assert client.post("/api/reports", headers=worker, json={**week, "week_number": 11}).status_code == 403
    assert client.put(f"/api/reports/{rep.json()['id']}", headers=worker, json={"entries": []}).status_code == 403
    assert client.get(f"/api/reports/{rep.json()['id']}", headers=worker).status_code == 200
    assert client.post(f"/api/reports/{rep.json()['id']}/submit", headers=worker).status_code == 403

    # Switching back restores everything
    client.post("/api/me/role", headers=owner, json={"role": "company", "password": pw, "accept_liability": True})
    assert client.get(f"/api/firms/{fid}", headers=owner).status_code == 200
    assert client.get("/api/firms/mine", headers=owner).json()["firms"][0]["paused"] is False
    assert proj["id"] in {p["id"] for p in client.get("/api/projects", headers=owner).json()}
    assert [f["name"] for f in client.get("/api/firms/search", params={"q": "tauko qz"}).json()] == ["Tauko Qz Oy"]
    assert client.post(f"/api/reports/{rep.json()['id']}/submit", headers=worker).status_code == 200


def test_joining_fills_an_empty_employer(client):
    owner = _person(client, "f15-owner@example.com", role="company")
    firm = _firm(client, owner, name="Työnantaja Oy", base=1001501)
    fid, code = firm["id"], firm["invite_code"]

    # Join request approved: an employee with no employer gets the firm
    worker = _person(client, "f15-worker@example.com")
    client.post(f"/api/firms/join/{code}", headers=worker)
    client.post(f"/api/firms/{fid}/members/{_uid(client, worker)}/approve", headers=owner)
    assert client.get("/api/me", headers=worker).json()["employer"] == "Työnantaja Oy"

    # A name the employee typed is kept
    named = _person(client, "f15-named@example.com")
    client.patch("/api/me", headers=named, json={"employer": "Oma Työnantaja"})
    client.post(f"/api/firms/join/{code}", headers=named)
    client.post(f"/api/firms/{fid}/members/{_uid(client, named)}/approve", headers=owner)
    assert client.get("/api/me", headers=named).json()["employer"] == "Oma Työnantaja"

    # Other roles have no employer field: unchanged
    free = _person(client, "f15-free@example.com", role="freelancer")
    client.post(f"/api/firms/join/{code}", headers=free)
    client.post(f"/api/firms/{fid}/members/{_uid(client, free)}/approve", headers=owner)
    assert client.get("/api/me", headers=free).json()["employer"] is None

    # Accepting an invite fills it too
    invited = _person(client, "f15-invited@example.com")
    client.post(f"/api/firms/{fid}/invites", headers=owner, json={"email": "f15-invited@example.com"})
    inv = client.get("/api/firms/mine", headers=invited).json()["invites"][0]
    client.post(f"/api/firms/invites/{inv['id']}/accept", headers=invited)
    assert client.get("/api/me", headers=invited).json()["employer"] == "Työnantaja Oy"


def test_owner_approves_own_week_at_once(client):
    owner = _person(client, "own1-owner@example.com", role="company")
    firm = _firm(client, owner, name="Oma Hyväksyntä Oy", base=1980001)
    w = _person(client, "own1-w@example.com")
    _join(client, owner, firm, w, "own1-w@example.com")
    proj = client.post(f"/api/firms/{firm['id']}/projects", headers=owner, json={"name": "Oma työmaa"}).json()
    client.put(f"/api/firms/{firm['id']}/projects/{proj['id']}/members", headers=owner,
               json={"user_ids": [_uid(client, owner), _uid(client, w)]})
    before = _count(client, owner)

    # The owner's own week: approved at once, no notification to themselves, locked
    mine = _report(client, owner, proj["id"], week=40)
    out = client.post(f"/api/reports/{mine['id']}/submit", headers=owner).json()
    assert out["review_status"] == "approved"
    assert _count(client, owner) == before
    detail = client.get(f"/api/firms/{firm['id']}/reports/{mine['id']}", headers=owner).json()
    assert detail["review_status"] == "approved"
    assert client.put(f"/api/reports/{mine['id']}", headers=owner, json={"entries": ENTRIES}).status_code == 409
    # Not a shared site: nothing to forward
    assert client.post(f"/api/firms/{firm['id']}/reports/{mine['id']}/forward", headers=owner).status_code == 400

    # A worker's week still waits for the owner
    theirs = _report(client, w, proj["id"], week=40)
    assert client.post(f"/api/reports/{theirs['id']}/submit", headers=w).json()["review_status"] == "submitted"
    assert _count(client, owner) == before + 1
