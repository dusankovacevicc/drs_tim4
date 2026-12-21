from app.extensions import db
from app.models import RoleRequest, RoleRequestStatus

from .helpers import auth, make_user


def test_slanje_zahteva(client):
    _, token = make_user(client, "pera@test.com")
    assert client.get("/api/users/me/role-request", headers=auth(token)).json["request"] is None

    r = client.post("/api/users/me/role-request", json={"message": "Vodim planinarsku sekciju"},
                    headers=auth(token))
    assert r.status_code == 201
    assert r.json["request"]["status"] == "PENDING"
    assert r.json["request"]["message"] == "Vodim planinarsku sekciju"

    mine = client.get("/api/users/me/role-request", headers=auth(token)).json["request"]
    assert mine["id"] == r.json["request"]["id"]


def test_poruka_je_opciona(client):
    _, token = make_user(client, "pera@test.com")
    r = client.post("/api/users/me/role-request", json={}, headers=auth(token))
    assert r.status_code == 201 and r.json["request"]["message"] is None


def test_poruka_najvise_500_karaktera(client):
    _, token = make_user(client, "pera@test.com")
    r = client.post("/api/users/me/role-request", json={"message": "a" * 501}, headers=auth(token))
    assert r.status_code == 400 and "message" in r.json["errors"]


def test_samo_jedan_zahtev_na_cekanju(client):
    _, token = make_user(client, "pera@test.com")
    client.post("/api/users/me/role-request", json={}, headers=auth(token))
    assert client.post("/api/users/me/role-request", json={}, headers=auth(token)).status_code == 409


def test_posle_odbijanja_moze_nov_zahtev(client):
    _, token = make_user(client, "pera@test.com")
    rid = client.post("/api/users/me/role-request", json={}, headers=auth(token)).json["request"]["id"]
    req = db.session.get(RoleRequest, rid)
    req.status = RoleRequestStatus.REJECTED
    req.rejection_reason = "Premalo iskustva"
    db.session.commit()

    mine = client.get("/api/users/me/role-request", headers=auth(token)).json["request"]
    assert mine["status"] == "REJECTED" and mine["rejectionReason"] == "Premalo iskustva"
    assert client.post("/api/users/me/role-request", json={}, headers=auth(token)).status_code == 201


def test_autor_i_admin_ne_salju_zahtev(client):
    _, autor = make_user(client, "autor@test.com", role="AUTOR")
    _, admin = make_user(client, "admin@test.com", role="ADMIN")
    for token in (autor, admin):
        assert client.post("/api/users/me/role-request", json={}, headers=auth(token)).status_code == 403


def test_bez_prijave(client):
    assert client.post("/api/users/me/role-request", json={}).status_code == 401
    assert client.get("/api/users/me/role-request").status_code == 401
