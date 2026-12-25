"""A firm's chosen reports as one ZIP: a PDF per report and yhteenveto.csv."""
import io
import zipfile

from tests.test_firms import _firm, _join, _person, _uid


def _setup(client):
    owner = _person(client, "zip-owner@example.com", role="company")
    firm = _firm(client, owner, name="Arkisto Oy", base=1990011)
    fid = firm["id"]
    w = _person(client, "zip-w@example.com")
    _join(client, owner, firm, w, "zip-w@example.com")
    a = client.post(f"/api/firms/{fid}/projects", headers=owner, json={"name": "Työmaa Ä", "hour_price": 40}).json()
    b = client.post(f"/api/firms/{fid}/projects", headers=owner, json={"name": "Työmaa B", "hour_price": 40}).json()
    for p in (a, b):
        client.put(f"/api/firms/{fid}/projects/{p['id']}/members", headers=owner, json={"user_ids": [_uid(client, w)]})
    reps = []
    for pid, week, entries in [
        (a["id"], 10, [{"day": "Ma", "hours": "8", "description": "Työ"},
                       {"day": "Ti", "hours": "2", "description": "Työ", "overtime": 50}]),
        (a["id"], 11, [{"day": "Ma", "hours": "4", "area": "5", "description": "Työ"}]),
        (b["id"], 11, [{"day": "Ma", "hours": "1", "description": "Työ"}]),
    ]:
        rep = client.post("/api/reports", headers=w, json={
            "week_number": week, "year": 2026, "status": "saved", "project_id": pid, "entries": entries}).json()
        client.post(f"/api/reports/{rep['id']}/submit", headers=w)
        reps.append(rep)
    draft = client.post("/api/reports", headers=w, json={
        "week_number": 12, "year": 2026, "status": "saved", "project_id": a["id"], "entries": []}).json()
    return owner, w, fid, a, b, reps, draft


def _zip(resp):
    assert resp.status_code == 200, resp.text
    assert resp.headers["content-type"] == "application/zip"
    assert 'filename="Arkisto-Oy_raportit_' in resp.headers["content-disposition"]
    z = zipfile.ZipFile(io.BytesIO(resp.content))
    csv_rows = z.read("yhteenveto.csv").decode("utf-8-sig").strip().split("\r\n")
    return z.namelist(), [r.split(";") for r in csv_rows]


def test_archive_of_chosen_reports(client):
    owner, w, fid, a, b, reps, draft = _setup(client)
    url = f"/api/firms/{fid}/reports/archive"

    # Two ticked reports (+ a draft and a stranger's id, which are skipped)
    ids = f"{reps[0]['id']},{reps[2]['id']},{draft['id']},999999"
    names, rows = _zip(client.get(url, headers=owner, params={"ids": ids}))
    assert sorted(n for n in names if n.endswith(".pdf")) == [
        "vk10_2026_Testi-Henkilo_Tyomaa-A.pdf", "vk11_2026_Testi-Henkilo_Tyomaa-B.pdf"]
    assert rows[0] == ["Viikko", "Vuosi", "Tekijä", "Projekti", "Tila", "Tunnit", "Ylityötunnit", "m²", "€"]
    by_week = {r[0]: r for r in rows[1:-1]}
    assert by_week["10"][2:] == ["Testi Henkilö", "Työmaa Ä", "Odottaa hyväksyntää", "10,00", "2,00", "0,00", "440,00"]
    assert rows[-1][0] == "Yhteensä" and rows[-1][5] == "11,00" and rows[-1][8] == "480,00"

    # Without prices: no € column
    _, rows = _zip(client.get(url, headers=owner, params={"ids": ids, "prices": "false"}))
    assert rows[0][-1] == "m²" and len(rows[1]) == 8

    # All matching the list's filter
    names, rows = _zip(client.get(url, headers=owner, params={"all": "true", "project_id": a["id"]}))
    assert len([n for n in names if n.endswith(".pdf")]) == 2 and len(rows) == 4
    names, _ = _zip(client.get(url, headers=owner, params={"all": "true"}))
    assert len(names) == 4

    # Nothing to give, bad ids, a worker, no login
    assert client.get(url, headers=owner, params={"ids": str(draft["id"])}).status_code == 404
    assert client.get(url, headers=owner, params={"ids": "x"}).status_code == 422
    assert client.get(url, headers=w, params={"all": "true"}).status_code in (403, 404)
    assert client.get(url, params={"all": "true"}).status_code == 401

    # A download ticket opens the archive (the browser's link), only for its own path
    ticket = client.post("/api/downloads/ticket", headers=owner, json={"path": url}).json()["ticket"]
    names, _ = _zip(client.get(url, params={"all": "true", "ticket": ticket}))
    assert len(names) == 4
    assert client.get(f"/api/firms/{fid}/reports/{reps[0]['id']}/pdf", params={"ticket": ticket}).status_code == 401


def test_report_list_page_size(client):
    owner = _person(client, "zip-size@example.com", role="company")
    firm = _firm(client, owner, name="Sivu Oy", base=1990012)
    url = f"/api/firms/{firm['id']}/reports"
    assert client.get(url, headers=owner, params={"size": 50}).json()["page_size"] == 50
    assert client.get(url, headers=owner, params={"size": 7}).json()["page_size"] == 25
    assert client.get(url, headers=owner).json()["page_size"] == 25
