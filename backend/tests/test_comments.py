import io

import pytest

from app.models import TrailComment

from .helpers import auth, make_user
from .test_trails import TRAIL

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


@pytest.fixture
def emails(monkeypatch):
    """Hvata imejlove umesto da ih stavlja u red."""
    sent = []
    monkeypatch.setattr("app.interactions.comments.send_email",
                        lambda to, subject, body: sent.append({"to": to, "subject": subject, "body": body}))
    return sent


@pytest.fixture
def trail(client):
    """Staza autora Marka; vraca (trail_id, token_autora)."""
    _, token = make_user(client, "marko@test.com", role="AUTOR", first="Marko")
    trail_id = client.post("/api/trails", json=TRAIL, headers=auth(token)).json["trail"]["id"]
    return trail_id, token


def post_comment(client, trail_id, token, title="Odlicna tura", text="Staza dobro markirana.", image=None):
    data = {"title": title, "text": text}
    if image is not None:
        data["image"] = (io.BytesIO(image), "slika.png")
    return client.post(f"/api/trails/{trail_id}/comments", headers=auth(token), data=data,
                       content_type="multipart/form-data")


def test_komentar_i_imejl_autoru(client, trail, emails):
    trail_id, _ = trail
    _, token = make_user(client, "ana@test.com", first="Ana")
    r = post_comment(client, trail_id, token)
    assert r.status_code == 201
    c = r.json["comment"]
    assert c["title"] == "Odlicna tura" and c["text"] == "Staza dobro markirana." and c["imageUrl"] is None
    assert c["author"]["firstName"] == "Ana" and "email" not in c["author"]
    assert c["createdAt"].endswith("Z")

    assert len(emails) == 1
    mail = emails[0]
    assert mail["to"] == "marko@test.com"
    assert TRAIL["name"] in mail["subject"]
    assert "Ana Peric" in mail["body"] and TRAIL["name"] in mail["body"] and "Staza dobro markirana." in mail["body"]


def test_autor_komentarise_svoju_stazu_bez_imejla(client, trail, emails):
    trail_id, author_token = trail
    assert post_comment(client, trail_id, author_token).status_code == 201
    assert emails == []


def test_komentar_kao_json(client, trail, emails):
    trail_id, _ = trail
    _, token = make_user(client, "ana@test.com")
    r = client.post(f"/api/trails/{trail_id}/comments", json={"title": "Naslov", "text": "Tekst"}, headers=auth(token))
    assert r.status_code == 201 and r.json["comment"]["title"] == "Naslov"


def test_komentar_sa_slikom(client, trail, emails):
    trail_id, _ = trail
    _, token = make_user(client, "ana@test.com")
    r = post_comment(client, trail_id, token, image=PNG)
    assert r.status_code == 201
    url = r.json["comment"]["imageUrl"]
    assert url.startswith("/api/uploads/comments/") and client.get(url).status_code == 200


@pytest.mark.parametrize("title,text,field", [
    ("", "Tekst", "title"),
    ("   ", "Tekst", "title"),
    ("x" * 101, "Tekst", "title"),
    ("Naslov", "", "text"),
    ("Naslov", "x" * 2001, "text"),
])
def test_neispravan_komentar(client, trail, emails, title, text, field):
    trail_id, _ = trail
    _, token = make_user(client, "ana@test.com")
    r = post_comment(client, trail_id, token, title=title, text=text)
    assert r.status_code == 400 and field in r.json["errors"]
    assert TrailComment.query.count() == 0 and emails == []


def test_slika_koja_nije_slika(client, trail, emails):
    trail_id, _ = trail
    _, token = make_user(client, "ana@test.com")
    r = post_comment(client, trail_id, token, image=b"ovo nije slika")
    assert r.status_code == 400 and "image" in r.json["errors"]
    assert TrailComment.query.count() == 0 and emails == []


def test_telo_koje_nije_recnik(client, trail):
    trail_id, _ = trail
    _, token = make_user(client, "ana@test.com")
    r = client.post(f"/api/trails/{trail_id}/comments", json=[1, 2], headers=auth(token))
    assert r.status_code == 400


def test_lista_najnoviji_prvi_i_strane(client, trail, emails):
    trail_id, _ = trail
    _, token = make_user(client, "ana@test.com")
    for i in range(3):
        post_comment(client, trail_id, token, title=f"Komentar {i}")
    r = client.get(f"/api/trails/{trail_id}/comments")  # javno, bez prijave
    assert r.status_code == 200 and r.json["total"] == 3
    assert [c["title"] for c in r.json["comments"]] == ["Komentar 2", "Komentar 1", "Komentar 0"]
    r = client.get(f"/api/trails/{trail_id}/comments?perPage=2&page=2")
    assert r.json["pages"] == 2 and [c["title"] for c in r.json["comments"]] == ["Komentar 0"]
    assert client.get(f"/api/trails/{trail_id}/comments?page=abc").status_code == 200


def test_brisanje_svog_tudjeg_i_admin(client, trail, emails):
    trail_id, author_token = trail
    _, ana = make_user(client, "ana@test.com")
    _, admin = make_user(client, "admin@test.com", role="ADMIN")
    first = post_comment(client, trail_id, ana, image=PNG).json["comment"]
    second = post_comment(client, trail_id, ana).json["comment"]

    # ni autor staze ni drugi korisnik ne brisu tudji komentar
    assert client.delete(f"/api/trails/{trail_id}/comments/{first['id']}", headers=auth(author_token)).status_code == 403
    assert client.delete(f"/api/trails/{trail_id}/comments/{first['id']}", headers=auth(ana)).status_code == 204
    assert client.get(first["imageUrl"]).status_code == 404  # i slika je obrisana
    assert client.delete(f"/api/trails/{trail_id}/comments/{second['id']}", headers=auth(admin)).status_code == 204
    assert client.delete(f"/api/trails/{trail_id}/comments/{second['id']}", headers=auth(ana)).status_code == 404


def test_nepostojeca_staza_pogresna_staza_i_bez_prijave(client, trail, emails):
    trail_id, author_token = trail
    _, ana = make_user(client, "ana@test.com")
    other_trail = client.post("/api/trails", json={**TRAIL, "name": "Druga"}, headers=auth(author_token)).json["trail"]["id"]
    cid = post_comment(client, trail_id, ana).json["comment"]["id"]
    assert post_comment(client, 999, ana).status_code == 404
    assert client.get("/api/trails/999/comments").status_code == 404
    assert client.post(f"/api/trails/{trail_id}/comments", json={"title": "a", "text": "b"}).status_code == 401
    assert client.delete(f"/api/trails/{other_trail}/comments/{cid}", headers=auth(ana)).status_code == 404


def test_brisanje_staze_brise_komentare_i_slike(client, trail, emails):
    trail_id, author_token = trail
    _, ana = make_user(client, "ana@test.com")
    url = post_comment(client, trail_id, ana, image=PNG).json["comment"]["imageUrl"]
    assert client.delete(f"/api/trails/{trail_id}", headers=auth(author_token)).status_code == 204
    assert TrailComment.query.count() == 0 and client.get(url).status_code == 404


def test_admin_brise_nalog_sa_komentarima_i_slikama(client, trail, emails):
    trail_id, author_token = trail
    ana_id, ana = make_user(client, "ana@test.com")
    _, admin = make_user(client, "admin@test.com", role="ADMIN")
    ana_url = post_comment(client, trail_id, ana, image=PNG).json["comment"]["imageUrl"]
    assert client.delete(f"/api/admin/users/{ana_id}", headers=auth(admin)).status_code == 204
    assert TrailComment.query.count() == 0 and client.get(ana_url).status_code == 404


def test_novi_red_iz_browsera_se_broji_kao_jedan_znak(client, trail, emails):
    trail_id, _ = trail
    _, token = make_user(client, "ana@test.com")
    text = ("x" * 99 + "\n") * 19 + "x" * 98  # 1998 znakova, 19 novih redova
    r = post_comment(client, trail_id, token, text=text.replace("\n", "\r\n"))  # kako ga salje browser
    assert r.status_code == 201
    assert r.json["comment"]["text"] == text


def test_ucitaj_jos_posle_brisanja_i_novog_komentara(client, trail, emails):
    trail_id, _ = trail
    _, token = make_user(client, "ana@test.com")
    for i in range(12):
        post_comment(client, trail_id, token, title=f"K{i}")
    first = client.get(f"/api/trails/{trail_id}/comments?perPage=10").json
    assert first["hasMore"] is True
    shown = [c["title"] for c in first["comments"]]  # K11 ... K2

    # u medjuvremenu: jedan obrisan, jedan nov
    client.delete(f"/api/trails/{trail_id}/comments/{first['comments'][0]['id']}", headers=auth(token))
    post_comment(client, trail_id, token, title="Nov")

    last_id = first["comments"][-1]["id"]
    more = client.get(f"/api/trails/{trail_id}/comments?perPage=10&before={last_id}").json
    assert [c["title"] for c in more["comments"]] == ["K1", "K0"]  # nista preskoceno, nista dvaput
    assert more["hasMore"] is False and more["total"] == 12
    assert len(set(shown) | {"K1", "K0"}) == 12
