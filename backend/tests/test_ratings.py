import pytest

from app.extensions import db
from app.models import TrailRating

from .helpers import auth, make_user
from .test_trails import TRAIL


@pytest.fixture
def trail(client):
    """Staza koju je objavio autor; vraca (trail_id, token_autora)."""
    _, token = make_user(client, "autor@test.com", role="AUTOR")
    trail_id = client.post("/api/trails", json=TRAIL, headers=auth(token)).json["trail"]["id"]
    return trail_id, token


def rate(client, trail_id, token, value):
    return client.put(f"/api/trails/{trail_id}/rating", json={"value": value}, headers=auth(token))


def test_planinar_ocenjuje_stazu(client, trail):
    trail_id, _ = trail
    _, token = make_user(client, "pera@test.com")
    r = rate(client, trail_id, token, 4)
    assert r.status_code == 200
    assert r.json["rating"] == {"average": 4.0, "count": 1, "mine": 4}


def test_promena_ocene_ne_pravi_novu(client, trail):
    trail_id, _ = trail
    _, token = make_user(client, "pera@test.com")
    rate(client, trail_id, token, 5)
    r = rate(client, trail_id, token, 2)
    assert r.json["rating"] == {"average": 2.0, "count": 1, "mine": 2}
    assert TrailRating.query.count() == 1


def test_prosek_vise_korisnika(client, trail):
    trail_id, _ = trail
    for i, value in enumerate([5, 4, 4]):
        _, token = make_user(client, f"u{i}@test.com")
        rate(client, trail_id, token, value)
    r = client.get(f"/api/trails/{trail_id}/rating")  # javno, bez prijave
    assert r.status_code == 200
    assert r.json["rating"] == {"average": 4.33, "count": 3, "mine": None}


def test_bez_ocena(client, trail):
    trail_id, _ = trail
    assert client.get(f"/api/trails/{trail_id}/rating").json["rating"] == {"average": None, "count": 0, "mine": None}


def test_autor_ne_ocenjuje_svoju_stazu(client, trail):
    trail_id, author_token = trail
    assert rate(client, trail_id, author_token, 5).status_code == 403
    _, other_author = make_user(client, "autor2@test.com", role="AUTOR")
    assert rate(client, trail_id, other_author, 5).status_code == 200  # tudju moze


@pytest.mark.parametrize("value", [0, 6, 4.5, "x", "", True, None, [5]])
def test_neispravna_ocena(client, trail, value):
    trail_id, _ = trail
    _, token = make_user(client, "pera@test.com")
    r = rate(client, trail_id, token, value)
    assert r.status_code == 400 and "value" in r.json["errors"]


def test_ocena_kao_tekst(client, trail):
    trail_id, _ = trail
    _, token = make_user(client, "pera@test.com")
    assert rate(client, trail_id, token, "3").json["rating"]["mine"] == 3


def test_povlacenje_ocene(client, trail):
    trail_id, _ = trail
    _, token = make_user(client, "pera@test.com")
    rate(client, trail_id, token, 4)
    r = client.delete(f"/api/trails/{trail_id}/rating", headers=auth(token))
    assert r.status_code == 200 and r.json["rating"] == {"average": None, "count": 0, "mine": None}


def test_nepostojeca_staza_i_bez_prijave(client, trail):
    trail_id, _ = trail
    _, token = make_user(client, "pera@test.com")
    assert rate(client, 999, token, 4).status_code == 404
    assert client.get("/api/trails/999/rating").status_code == 404
    assert client.put(f"/api/trails/{trail_id}/rating", json={"value": 4}).status_code == 401
    assert client.delete(f"/api/trails/{trail_id}/rating").status_code == 401


def test_brisanje_staze_brise_ocene(client, trail):
    trail_id, author_token = trail
    _, token = make_user(client, "pera@test.com")
    rate(client, trail_id, token, 4)
    assert client.delete(f"/api/trails/{trail_id}", headers=auth(author_token)).status_code == 204
    assert TrailRating.query.count() == 0


def test_brisanje_korisnika_brise_njegove_ocene(client, trail):
    trail_id, _ = trail
    user_id, token = make_user(client, "pera@test.com")
    rate(client, trail_id, token, 1)
    from app.models import User
    db.session.delete(db.session.get(User, user_id))
    db.session.commit()
    assert client.get(f"/api/trails/{trail_id}/rating").json["rating"]["count"] == 0
