import io

import pytest

from .helpers import auth, make_user

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


@pytest.fixture
def emails(monkeypatch):
    """Hvata imejlove umesto da ih stavlja u red."""
    sent = []
    monkeypatch.setattr("app.admin.routes.send_email",
                        lambda to, subject, body: sent.append({"to": to, "subject": subject, "body": body}))
    return sent


def send_request(client, token):
    return client.post("/api/users/me/role-request", json={}, headers=auth(token)).json["request"]["id"]


def test_samo_admin_pristupa(client):
    _, planinar = make_user(client, "pera@test.com")
    _, autor = make_user(client, "autor@test.com", role="AUTOR")
    for token in (planinar, autor):
        assert client.get("/api/admin/users", headers=auth(token)).status_code == 403
        assert client.get("/api/admin/role-requests", headers=auth(token)).status_code == 403
        assert client.post("/api/admin/role-requests/1/approve", headers=auth(token)).status_code == 403
    assert client.get("/api/admin/users").status_code == 401


def test_odobravanje(client, emails):
    _, admin = make_user(client, "admin@test.com", role="ADMIN")
    _, user = make_user(client, "pera@test.com")
    rid = send_request(client, user)

    pending = client.get("/api/admin/role-requests", headers=auth(admin)).json["requests"]
    assert [p["id"] for p in pending] == [rid]
    assert pending[0]["user"]["email"] == "pera@test.com"

    r = client.post(f"/api/admin/role-requests/{rid}/approve", headers=auth(admin))
    assert r.status_code == 200
    assert r.json["request"]["status"] == "APPROVED"
    assert r.json["request"]["decidedAt"].endswith("Z")
    assert client.get("/api/auth/me", headers=auth(user)).json["user"]["role"] == "AUTOR"
    assert client.get("/api/admin/role-requests", headers=auth(admin)).json["requests"] == []

    assert emails[0]["to"] == "pera@test.com" and "odobren" in emails[0]["subject"]
    # o istom zahtevu ne moze dva puta
    assert client.post(f"/api/admin/role-requests/{rid}/approve", headers=auth(admin)).status_code == 409
    assert client.post(f"/api/admin/role-requests/{rid}/reject", json={"reason": "Kasno"},
                       headers=auth(admin)).status_code == 409


def test_odbijanje_trazi_razlog(client, emails):
    _, admin = make_user(client, "admin@test.com", role="ADMIN")
    _, user = make_user(client, "pera@test.com")
    rid = send_request(client, user)

    for reason in ("", "  ", "ab", "x" * 501):
        r = client.post(f"/api/admin/role-requests/{rid}/reject", json={"reason": reason}, headers=auth(admin))
        assert r.status_code == 400 and "reason" in r.json["errors"]
    assert emails == []

    r = client.post(f"/api/admin/role-requests/{rid}/reject", json={"reason": "Premalo iskustva"},
                    headers=auth(admin))
    assert r.status_code == 200 and r.json["request"]["status"] == "REJECTED"
    mine = client.get("/api/users/me/role-request", headers=auth(user)).json["request"]
    assert mine["rejectionReason"] == "Premalo iskustva"
    assert client.get("/api/auth/me", headers=auth(user)).json["user"]["role"] == "PLANINAR"
    assert "Premalo iskustva" in emails[0]["body"] and "odbijen" in emails[0]["subject"]


def test_imejl_ide_u_red(client):
    """Bez monkeypatch-a: imejl zavrsi u Redis redu koji prazni email worker."""
    from app.emails import QUEUE_KEY
    from app.extensions import redis_client

    _, admin = make_user(client, "admin@test.com", role="ADMIN")
    _, user = make_user(client, "pera@test.com")
    rid = send_request(client, user)
    client.post(f"/api/admin/role-requests/{rid}/approve", headers=auth(admin))
    assert redis_client.llen(QUEUE_KEY) == 1


def test_svi_zahtevi_i_nepoznat_status(client):
    _, admin = make_user(client, "admin@test.com", role="ADMIN")
    _, user = make_user(client, "pera@test.com")
    rid = send_request(client, user)
    client.post(f"/api/admin/role-requests/{rid}/reject", json={"reason": "Ne sada"}, headers=auth(admin))
    send_request(client, user)

    assert len(client.get("/api/admin/role-requests?status=ALL", headers=auth(admin)).json["requests"]) == 2
    assert len(client.get("/api/admin/role-requests?status=rejected", headers=auth(admin)).json["requests"]) == 1
    assert client.get("/api/admin/role-requests?status=X", headers=auth(admin)).status_code == 400
    assert client.post("/api/admin/role-requests/999/approve", headers=auth(admin)).status_code == 404


def test_lista_korisnika(client):
    _, admin = make_user(client, "admin@test.com", role="ADMIN")
    make_user(client, "pera@test.com", first="Pera")
    make_user(client, "mika@test.com", first="Mika")
    make_user(client, "autor@test.com", role="AUTOR")

    assert len(client.get("/api/admin/users", headers=auth(admin)).json["users"]) == 4
    found = client.get("/api/admin/users?q=MIKA", headers=auth(admin)).json["users"]
    assert [u["email"] for u in found] == ["mika@test.com"]
    assert len(client.get("/api/admin/users?role=planinar", headers=auth(admin)).json["users"]) == 2
    assert client.get("/api/admin/users?role=X", headers=auth(admin)).status_code == 400


def test_brisanje_naloga(client):
    admin_id, admin = make_user(client, "admin@test.com", role="ADMIN")
    other_admin_id, _ = make_user(client, "admin2@test.com", role="ADMIN")
    uid, user = make_user(client, "pera@test.com")
    send_request(client, user)
    url = client.post("/api/users/me/image", headers=auth(user), data={"image": (io.BytesIO(PNG), "ja.png")},
                      content_type="multipart/form-data").json["user"]["profileImageUrl"]

    assert client.delete(f"/api/admin/users/{admin_id}", headers=auth(admin)).status_code == 400
    assert client.delete(f"/api/admin/users/{other_admin_id}", headers=auth(admin)).status_code == 400

    assert client.delete(f"/api/admin/users/{uid}", headers=auth(admin)).status_code == 204
    assert client.delete(f"/api/admin/users/{uid}", headers=auth(admin)).status_code == 404
    # nestaju i zahtev i profilna slika, a token obrisanog korisnika vise ne vazi
    assert client.get("/api/admin/role-requests?status=ALL", headers=auth(admin)).json["requests"] == []
    assert client.get(url).status_code == 404
    assert client.get("/api/users/me/role-request", headers=auth(user)).status_code == 401
