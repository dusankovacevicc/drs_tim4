import pytest

from app.extensions import db
from app.models import FavoriteTrail, User

from .helpers import auth, make_user
from .test_trails import TRAIL


@pytest.fixture
def author(client):
    _, token = make_user(client, "autor@test.com", role="AUTOR")
    return token


def new_trail(client, author_token, name=TRAIL["name"]):
    return client.post("/api/trails", json={**TRAIL, "name": name}, headers=auth(author_token)).json["trail"]["id"]


def add(client, trail_id, token):
    return client.put(f"/api/trails/{trail_id}/favorite", headers=auth(token))


def test_dodavanje_i_uklanjanje(client, author):
    trail_id = new_trail(client, author)
    _, token = make_user(client, "pera@test.com")
    r = add(client, trail_id, token)
    assert r.status_code == 200 and r.json["favorite"] == {"count": 1, "isFavorite": True}
    r = client.delete(f"/api/trails/{trail_id}/favorite", headers=auth(token))
    assert r.status_code == 200 and r.json["favorite"] == {"count": 0, "isFavorite": False}


def test_dvostruko_dodavanje_ne_pravi_duplikat(client, author):
    trail_id = new_trail(client, author)
    _, token = make_user(client, "pera@test.com")
    add(client, trail_id, token)
    assert add(client, trail_id, token).json["favorite"]["count"] == 1
    assert FavoriteTrail.query.count() == 1


def test_broj_je_javan(client, author):
    trail_id = new_trail(client, author)
    for i in range(3):
        _, token = make_user(client, f"u{i}@test.com")
        add(client, trail_id, token)
    r = client.get(f"/api/trails/{trail_id}/favorite")
    assert r.status_code == 200 and r.json["favorite"] == {"count": 3, "isFavorite": None}
    _, other = make_user(client, "drugi@test.com")
    assert client.get(f"/api/trails/{trail_id}/favorite", headers=auth(other)).json["favorite"]["isFavorite"] is False


def test_autor_ne_dodaje_svoju_stazu(client, author):
    trail_id = new_trail(client, author)
    assert add(client, trail_id, author).status_code == 403


def test_moje_omiljene_poslednja_dodata_prva(client, author):
    first = new_trail(client, author, "Prva staza")
    second = new_trail(client, author, "Druga staza")
    new_trail(client, author, "Treca, nije u omiljenim")
    _, token = make_user(client, "pera@test.com")
    add(client, first, token)
    add(client, second, token)
    r = client.get("/api/trails/favorites", headers=auth(token))
    assert r.status_code == 200 and r.json["total"] == 2
    assert [t["name"] for t in r.json["trails"]] == ["Druga staza", "Prva staza"]


def test_moje_omiljene_strane_i_tudje(client, author):
    trail_ids = [new_trail(client, author, f"Staza {i}") for i in range(3)]
    _, pera = make_user(client, "pera@test.com")
    _, mika = make_user(client, "mika@test.com")
    for trail_id in trail_ids:
        add(client, trail_id, pera)
    r = client.get("/api/trails/favorites?perPage=2&page=2", headers=auth(pera))
    assert r.json["total"] == 3 and r.json["pages"] == 2 and len(r.json["trails"]) == 1
    assert client.get("/api/trails/favorites", headers=auth(mika)).json["total"] == 0


def test_nepostojeca_staza_i_bez_prijave(client, author):
    trail_id = new_trail(client, author)
    _, token = make_user(client, "pera@test.com")
    assert add(client, 999, token).status_code == 404
    assert client.get("/api/trails/999/favorite").status_code == 404
    assert client.put(f"/api/trails/{trail_id}/favorite").status_code == 401
    assert client.get("/api/trails/favorites").status_code == 401


def test_brisanje_staze_i_korisnika(client, author):
    trail_id = new_trail(client, author)
    user_id, token = make_user(client, "pera@test.com")
    _, mika = make_user(client, "mika@test.com")
    add(client, trail_id, token)
    add(client, trail_id, mika)
    db.session.delete(db.session.get(User, user_id))
    db.session.commit()
    assert FavoriteTrail.query.count() == 1
    assert client.delete(f"/api/trails/{trail_id}", headers=auth(author)).status_code == 204
    assert FavoriteTrail.query.count() == 0
