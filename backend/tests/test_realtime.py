from app.extensions import socketio

from .helpers import auth, make_user


def connect(app, token):
    return socketio.test_client(app, auth={"token": token})


def events(sc, name):
    return [e["args"][0] for e in sc.get_received() if e["name"] == name]


def test_bez_tokena_ili_sa_losim_tokenom_odbijen(app):
    assert not socketio.test_client(app).is_connected()
    assert not socketio.test_client(app, auth={"token": "los"}).is_connected()


def test_odjavljen_token_odbijen(app, client):
    _, token = make_user(client, "pera@test.com")
    client.post("/api/auth/logout", headers=auth(token))
    assert not connect(app, token).is_connected()


def test_admin_dobija_nov_zahtev(app, client):
    _, admin = make_user(client, "admin@test.com", role="ADMIN")
    _, other = make_user(client, "drugi@test.com")
    _, user = make_user(client, "pera@test.com")
    admin_ws, other_ws = connect(app, admin), connect(app, other)

    client.post("/api/users/me/role-request", json={"message": "Vodic"}, headers=auth(user))

    new = events(admin_ws, "role_request:new")
    assert len(new) == 1
    assert new[0]["user"]["email"] == "pera@test.com" and new[0]["message"] == "Vodic"
    assert events(other_ws, "role_request:new") == []  # planinar ne dobija admin dogadjaje


def test_odluka_stize_korisniku_i_adminima(app, client):
    _, admin = make_user(client, "admin@test.com", role="ADMIN")
    _, user = make_user(client, "pera@test.com")
    rid = client.post("/api/users/me/role-request", json={}, headers=auth(user)).json["request"]["id"]
    admin_ws, user_ws = connect(app, admin), connect(app, user)
    admin_ws.get_received()

    client.post(f"/api/admin/role-requests/{rid}/reject", json={"reason": "Premalo iskustva"},
                headers=auth(admin))
    mine = events(user_ws, "role_request:decided")
    assert mine[0]["status"] == "REJECTED" and mine[0]["rejectionReason"] == "Premalo iskustva"
    assert mine[0]["role"] == "PLANINAR"
    assert events(admin_ws, "role_request:decided")[0]["id"] == rid

    rid = client.post("/api/users/me/role-request", json={}, headers=auth(user)).json["request"]["id"]
    client.post(f"/api/admin/role-requests/{rid}/approve", headers=auth(admin))
    assert events(user_ws, "role_request:decided")[0]["role"] == "AUTOR"


def test_brisanje_naloga(app, client):
    _, admin = make_user(client, "admin@test.com", role="ADMIN")
    uid, user = make_user(client, "pera@test.com")
    rid = client.post("/api/users/me/role-request", json={}, headers=auth(user)).json["request"]["id"]
    admin_ws, user_ws = connect(app, admin), connect(app, user)

    client.delete(f"/api/admin/users/{uid}", headers=auth(admin))
    assert events(user_ws, "account:deleted") == [{}]
    assert events(admin_ws, "role_request:removed") == [{"id": rid}]
