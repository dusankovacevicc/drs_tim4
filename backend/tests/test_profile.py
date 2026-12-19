import io

from .helpers import PASSWORD, auth, make_user

PROFILE = {
    "firstName": "Petar", "lastName": "Petrovic", "email": "petar@test.com", "birthDate": "1999-01-02",
    "gender": "MUSKI", "country": "Srbija", "street": "Nova", "streetNumber": "5a",
}
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def test_izmena_profila(client):
    _, token = make_user(client, "pera@test.com")
    r = client.put("/api/users/me", json=PROFILE, headers=auth(token))
    assert r.status_code == 200
    assert r.json["user"]["firstName"] == "Petar"
    assert r.json["user"]["email"] == "petar@test.com"
    assert client.get("/api/auth/me", headers=auth(token)).json["user"]["streetNumber"] == "5a"


def test_izmena_profila_validacija(client):
    _, token = make_user(client, "pera@test.com")
    bad = {**PROFILE, "firstName": " ", "email": "nije-imejl", "birthDate": "2999-01-01", "gender": "X"}
    r = client.put("/api/users/me", json=bad, headers=auth(token))
    assert r.status_code == 400
    assert set(r.json["errors"]) == {"firstName", "email", "birthDate", "gender"}


def test_zauzet_imejl(client):
    make_user(client, "zauzet@test.com")
    _, token = make_user(client, "pera@test.com")
    r = client.put("/api/users/me", json={**PROFILE, "email": "ZAUZET@test.com"}, headers=auth(token))
    assert r.status_code == 409


def test_promena_lozinke(client):
    _, token = make_user(client, "pera@test.com")
    body = {**PROFILE, "newPassword": "NovaLozinka9", "currentPassword": "pogresna1"}
    assert client.put("/api/users/me", json=body, headers=auth(token)).status_code == 400

    body["currentPassword"] = PASSWORD
    assert client.put("/api/users/me", json=body, headers=auth(token)).status_code == 200
    login = client.post("/api/auth/login", json={"email": "petar@test.com", "password": "NovaLozinka9"})
    assert login.status_code == 200


def test_bez_tokena(client):
    assert client.put("/api/users/me", json=PROFILE).status_code == 401


def test_upload_profilne_slike(client, app):
    _, token = make_user(client, "pera@test.com")
    r = client.post("/api/users/me/image", headers=auth(token),
                    data={"image": (io.BytesIO(PNG), "ja.png")}, content_type="multipart/form-data")
    assert r.status_code == 200
    url = r.json["user"]["profileImageUrl"]
    assert url.startswith("/api/uploads/profiles/") and url.endswith(".png")
    assert client.get(url).data == PNG

    # nova slika brise staru
    r2 = client.post("/api/users/me/image", headers=auth(token),
                     data={"image": (io.BytesIO(PNG), "ja2.png")}, content_type="multipart/form-data")
    assert client.get(url).status_code == 404
    url2 = r2.json["user"]["profileImageUrl"]

    r3 = client.delete("/api/users/me/image", headers=auth(token))
    assert r3.json["user"]["profileImageUrl"] is None
    assert client.get(url2).status_code == 404


def test_upload_odbija_fajl_koji_nije_slika(client):
    _, token = make_user(client, "pera@test.com")
    r = client.post("/api/users/me/image", headers=auth(token),
                    data={"image": (io.BytesIO(b"<script>"), "slika.png")}, content_type="multipart/form-data")
    assert r.status_code == 400
    r = client.post("/api/users/me/image", headers=auth(token), data={}, content_type="multipart/form-data")
    assert r.status_code == 400
