"""Tests for the Support Room: tickets, replies, unread counts, attachments, limits."""
from io import BytesIO

import pytest
from PIL import Image

from app.models.support import SupportAttachment, SupportMessage, SupportTicket
from tests.conftest import TestingSessionLocal
from tests.test_account import _user
from tests.test_admin import _make_admin


def _jpeg_with_gps():
    img = Image.new("RGB", (2400, 1200), (40, 120, 200))
    exif = Image.Exif()
    exif.get_ifd(0x8825)[2] = (60.0, 10.0, 0.0)  # GPS latitude
    buf = BytesIO()
    img.save(buf, "JPEG", exif=exif.tobytes())
    return buf.getvalue()


def _open(client, h, subject="Ongelma", body="PDF ei lataudu", files=None, category="bug"):
    return client.post("/api/support/tickets", headers=h,
                       data={"subject": subject, "category": category, "body": body},
                       files=files or [])


@pytest.fixture(scope="module")
def support_admin(client):
    h = _user(client, "tuki@example.com")
    _make_admin("tuki@example.com")
    return h


def test_ticket_flow_and_unread(client, support_admin):
    h = _user(client, "asiakas@example.com")
    resp = _open(client, h)
    assert resp.status_code == 201, resp.text
    t = resp.json()
    assert t["status"] == "open" and len(t["messages"]) == 1 and t["unread"] is False

    # Admin sees it as unread in the inbox
    assert client.get("/api/admin/support/unread", headers=support_admin).json()["count"] >= 1
    inbox = client.get("/api/admin/support/tickets", params={"status": "open", "q": "asiakas"},
                       headers=support_admin).json()
    assert inbox["items"][0]["id"] == t["id"] and inbox["items"][0]["unread"] is True
    assert inbox["items"][0]["user"]["email"] == "asiakas@example.com"

    # Opening the thread marks it read for the admin
    client.get(f"/api/admin/support/tickets/{t['id']}", headers=support_admin)
    inbox = client.get("/api/admin/support/tickets", params={"q": "asiakas"}, headers=support_admin).json()
    assert inbox["items"][0]["unread"] is False

    # Admin reply: answered + unread for the user
    r = client.post(f"/api/admin/support/tickets/{t['id']}/messages", headers=support_admin,
                    data={"body": "Kokeile uudelleen"})
    assert r.status_code == 200 and r.json()["status"] == "answered"
    assert client.get("/api/support/unread", headers=h).json()["count"] == 1
    thread = client.get(f"/api/support/tickets/{t['id']}", headers=h).json()
    assert [m["is_admin"] for m in thread["messages"]] == [False, True]
    assert client.get("/api/support/unread", headers=h).json()["count"] == 0

    # User reply sets it back to open; close; replying reopens
    r = client.post(f"/api/support/tickets/{t['id']}/messages", headers=h, data={"body": "Ei auttanut"})
    assert r.json()["status"] == "open"
    assert client.post(f"/api/support/tickets/{t['id']}/close", headers=h).json()["status"] == "closed"
    r = client.post(f"/api/support/tickets/{t['id']}/messages", headers=h, data={"body": "Vielä yksi"})
    assert r.json()["status"] == "open"

    # Admin status change is logged
    client.post(f"/api/admin/support/tickets/{t['id']}/status", headers=support_admin, json={"status": "closed"})
    log = client.get("/api/admin/audit", params={"action": "support_status"}, headers=support_admin).json()
    assert log["items"][0]["details"]["status"] == ["open", "closed"]


def test_users_only_see_their_own(client):
    a = _user(client, "omat-a@example.com")
    b = _user(client, "omat-b@example.com")
    t = _open(client, a, files=[("files", ("s.jpg", _jpeg_with_gps(), "image/jpeg"))]).json()
    att_id = t["messages"][0]["attachments"][0]["id"]
    assert client.get(f"/api/support/tickets/{t['id']}", headers=b).status_code == 404
    assert client.post(f"/api/support/tickets/{t['id']}/messages", headers=b, data={"body": "x"}).status_code == 404
    assert client.get(f"/api/support/attachments/{att_id}", headers=b).status_code == 404
    assert client.get("/api/support/tickets", headers=b).json() == []
    assert client.get("/api/admin/support/tickets", headers=b).status_code == 403
    assert client.get("/api/admin/support/canned", headers=b).status_code == 403


def test_attachments_are_reencoded(client, support_admin):
    h = _user(client, "kuvakaappaus@example.com")
    t = _open(client, h, files=[("files", ("s.jpg", _jpeg_with_gps(), "image/jpeg"))]).json()
    att = t["messages"][0]["attachments"][0]
    assert (att["width"], att["height"]) == (1600, 800)
    for headers in (h, support_admin):
        img = client.get(f"/api/support/attachments/{att['id']}", headers=headers)
        assert img.status_code == 200 and img.headers["content-type"] == "image/webp"
    pic = Image.open(BytesIO(img.content))
    assert pic.format == "WEBP" and not dict(pic.getexif())

    big = ("files", ("big.jpg", b"0" * (2 * 1024 * 1024 + 1), "image/jpeg"))
    assert _open(client, h, files=[big]).status_code == 413
    bad = ("files", ("x.png", b"not an image", "image/png"))
    assert _open(client, h, files=[bad]).status_code == 400
    four = [("files", (f"{i}.jpg", _jpeg_with_gps(), "image/jpeg")) for i in range(4)]
    assert _open(client, h, files=four).status_code == 422


def test_validation(client):
    h = _user(client, "validointi@example.com")
    assert _open(client, h, subject=" ").status_code == 422
    assert _open(client, h, body=" ").status_code == 422
    assert _open(client, h, body="x" * 5001).status_code == 422
    assert _open(client, h, category="spam").status_code == 422


def test_limits(client):
    h = _user(client, "ahkera@example.com")
    for i in range(5):
        assert _open(client, h, subject=f"T{i}").status_code == 201
    assert _open(client, h, subject="T6").status_code == 429  # 5 open tickets

    h2 = _user(client, "puhelias@example.com")
    t = _open(client, h2).json()  # message 1
    codes = [client.post(f"/api/support/tickets/{t['id']}/messages", headers=h2, data={"body": f"m{i}"}).status_code
             for i in range(30)]
    assert codes[:29] == [200] * 29 and codes[29] == 429  # 30 per hour


def test_canned_replies(client, support_admin):
    r = client.post("/api/admin/support/canned", headers=support_admin,
                    json={"title": "PDF", "body": "Lataa PDF uudelleen raportin sivulta."})
    assert r.status_code == 201
    cid = r.json()["id"]
    client.put(f"/api/admin/support/canned/{cid}", headers=support_admin,
               json={"title": "PDF-ohje", "body": "Uusi teksti"})
    rows = client.get("/api/admin/support/canned", headers=support_admin).json()
    assert {"id": cid, "title": "PDF-ohje", "body": "Uusi teksti"} in rows
    assert client.delete(f"/api/admin/support/canned/{cid}", headers=support_admin).status_code == 204
    assert all(r["id"] != cid for r in client.get("/api/admin/support/canned", headers=support_admin).json())


def test_account_delete_removes_tickets(client):
    h = _user(client, "lahtija@example.com")
    t = _open(client, h, files=[("files", ("s.jpg", _jpeg_with_gps(), "image/jpeg"))]).json()
    assert client.post("/api/me/delete", headers=h, json={"password": "salasana321"}).status_code == 204
    with TestingSessionLocal() as db:
        assert db.get(SupportTicket, t["id"]) is None
        assert db.query(SupportMessage).filter_by(ticket_id=t["id"]).count() == 0
        att_id = t["messages"][0]["attachments"][0]["id"]
        assert db.get(SupportAttachment, att_id) is None
