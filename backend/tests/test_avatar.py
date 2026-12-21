"""Tests for profile image upload, public read, removal and cleanup."""
from io import BytesIO

from PIL import Image

from tests.test_account import _user


def _png(w=800, h=600, color=(0, 199, 147)):
    buf = BytesIO()
    Image.new("RGB", (w, h), color).save(buf, "PNG")
    return buf.getvalue()


def _upload(client, h, data, name="kuva.png", ctype="image/png"):
    return client.put("/api/me/avatar", headers=h, files={"file": (name, data, ctype)})


def test_upload_and_read_avatar(client):
    h = _user(client, "kuva@example.com")
    assert client.get("/api/me", headers=h).json()["avatar_url"] is None

    resp = _upload(client, h, _png())
    assert resp.status_code == 200, resp.text
    url = resp.json()["avatar_url"]
    assert url.startswith("/api/avatars/") and url.endswith(".webp")
    assert "avatar_key" not in resp.json()

    img = client.get(url)  # public: no token needed
    assert img.status_code == 200
    assert img.headers["content-type"] == "image/webp"
    assert "immutable" in img.headers["cache-control"]
    pic = Image.open(BytesIO(img.content))
    assert pic.format == "WEBP" and pic.size == (256, 256)

    # A new upload gets a new URL and the old one stops working
    url2 = _upload(client, h, _png(300, 900)).json()["avatar_url"]
    assert url2 != url
    assert client.get(url).status_code == 404
    assert client.get(url2).status_code == 200


def test_upload_rejects_non_images(client):
    h = _user(client, "eikuva@example.com")
    assert _upload(client, h, b"not an image", "x.png").status_code == 400
    assert _upload(client, h, b"%PDF-1.4 ...", "x.pdf", "application/pdf").status_code == 400


def test_upload_rejects_too_large(client):
    h = _user(client, "iso@example.com")
    assert _upload(client, h, b"0" * (2 * 1024 * 1024 + 1)).status_code == 413


def test_upload_requires_auth(client):
    assert client.put("/api/me/avatar", files={"file": ("k.png", _png(), "image/png")}).status_code == 401


def test_remove_avatar(client):
    h = _user(client, "poistakuva@example.com")
    url = _upload(client, h, _png()).json()["avatar_url"]
    resp = client.delete("/api/me/avatar", headers=h)
    assert resp.status_code == 200
    assert resp.json()["avatar_url"] is None
    assert client.get(url).status_code == 404


def test_account_delete_removes_avatar(client):
    h = _user(client, "tilikuva@example.com")
    url = _upload(client, h, _png()).json()["avatar_url"]
    assert client.post("/api/me/delete", headers=h, json={"password": "salasana321"}).status_code == 204
    assert client.get(url).status_code == 404


def test_unknown_avatar_404(client):
    assert client.get("/api/avatars/does-not-exist.webp").status_code == 404
