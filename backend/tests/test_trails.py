import io

from .helpers import auth, make_user

TRAIL = {
    "name": "Stara planina - uspon na Midzor sa Babinog zuba",
    "mountain": "Stara planina",
    "trailType": "USPON_NA_VRH",
    "lengthKm": 14.5,
    "elevationGainM": 760,
    "highestPointM": 2169,
    "peakLatitude": 43.3958,
    "peakLongitude": 22.6772,
    "season": "LETO",
    "departureTime": "RANO_JUTRO",
    "durationMinutes": 360,
    "difficulty": "SREDNJA",
    "groupSizeMin": 2,
    "groupSizeMax": 10,
    "equipment": "Planinarske cipele, vetrovka, 2 l vode",
    "steps": ["Babin zub - Zekina cuka", "Zekina cuka - Midzor"],
    "isMarked": True,
    "hasWaterSource": False,
    "hasMountainHut": True,
    "kidFriendly": False,
    "petsAllowed": True,
}
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def create(client, token, **changes):
    return client.post("/api/trails", json={**TRAIL, **changes}, headers=auth(token))


def test_autor_pravi_stazu_i_svi_je_vide(client):
    author_id, token = make_user(client, "autor@test.com", role="AUTOR")
    r = create(client, token)
    assert r.status_code == 201
    trail = r.json["trail"]
    assert trail["author"]["id"] == author_id
    assert trail["steps"] == TRAIL["steps"]
    assert trail["peakLatitude"] == 43.3958 and trail["hasMountainHut"] is True

    # lista i stranica staze su javne (bez tokena)
    lista = client.get("/api/trails")
    assert lista.status_code == 200 and lista.json["total"] == 1
    assert lista.json["trails"][0]["name"] == TRAIL["name"]
    assert client.get(f"/api/trails/{trail['id']}").json["trail"]["equipment"] == TRAIL["equipment"]


def test_planinar_ne_moze_da_napravi_stazu(client):
    _, token = make_user(client, "planinar@test.com")
    assert create(client, token).status_code == 403
    assert client.post("/api/trails", json=TRAIL).status_code == 401


def test_validacija(client):
    _, token = make_user(client, "autor@test.com", role="AUTOR")
    r = create(client, token, name=" ", peakLatitude=95, lengthKm="abc", difficulty="TESKA",
               groupSizeMin=8, groupSizeMax=3, steps=[], isMarked="da", durationMinutes=1.5)
    assert r.status_code == 400
    assert set(r.json["errors"]) == {"name", "peakLatitude", "lengthKm", "difficulty",
                                     "groupSizeMax", "steps", "isMarked", "durationMinutes"}

    bez_koordinata = {k: v for k, v in TRAIL.items() if k not in ("peakLatitude", "peakLongitude")}
    r = client.post("/api/trails", json=bez_koordinata, headers=auth(token))
    assert set(r.json["errors"]) == {"peakLatitude", "peakLongitude"}


def test_samo_autor_menja_i_brise(client):
    _, token = make_user(client, "autor@test.com", role="AUTOR")
    _, drugi = make_user(client, "drugi@test.com", role="AUTOR")
    _, admin = make_user(client, "admin@test.com", role="ADMIN")
    trail_id = create(client, token).json["trail"]["id"]

    izmena = {**TRAIL, "name": "Nova ruta na Midzor", "steps": ["Samo jedna deonica"]}
    for tudji in (drugi, admin):
        assert client.put(f"/api/trails/{trail_id}", json=izmena, headers=auth(tudji)).status_code == 403
        assert client.delete(f"/api/trails/{trail_id}", headers=auth(tudji)).status_code == 403

    r = client.put(f"/api/trails/{trail_id}", json=izmena, headers=auth(token))
    assert r.status_code == 200
    assert r.json["trail"]["name"] == "Nova ruta na Midzor"
    assert r.json["trail"]["steps"] == ["Samo jedna deonica"]

    assert client.delete(f"/api/trails/{trail_id}", headers=auth(token)).status_code == 204
    assert client.get(f"/api/trails/{trail_id}").status_code == 404
    assert client.delete(f"/api/trails/{trail_id}", headers=auth(token)).status_code == 404


def test_filteri_i_strane(client):
    _, token = make_user(client, "autor@test.com", role="AUTOR")
    create(client, token, name="Kopaonik - Pancicev vrh", mountain="Kopaonik", difficulty="LAKA")
    create(client, token, name="Tara - Banjska stena", mountain="Tara")
    create(client, token)

    assert client.get("/api/trails?mountain=Tara").json["total"] == 1
    assert client.get("/api/trails?difficulty=laka").json["total"] == 1
    assert client.get("/api/trails?q=midzor").json["total"] == 1
    strana = client.get("/api/trails?perPage=2&page=2").json
    assert strana["total"] == 3 and strana["pages"] == 2 and len(strana["trails"]) == 1
    assert client.get("/api/trails/mountains").json["mountains"] == ["Kopaonik", "Stara planina", "Tara"]


def test_slika_staze(client):
    _, token = make_user(client, "autor@test.com", role="AUTOR")
    _, drugi = make_user(client, "drugi@test.com", role="AUTOR")
    trail_id = create(client, token).json["trail"]["id"]

    def upload(tok, data=PNG):
        return client.post(f"/api/trails/{trail_id}/image", headers=auth(tok),
                           data={"image": (io.BytesIO(data), "staza.png")}, content_type="multipart/form-data")

    assert upload(drugi).status_code == 403
    assert upload(token, b"<script>").status_code == 400

    r = upload(token)
    assert r.status_code == 200
    url = r.json["trail"]["imageUrl"]
    assert url.startswith("/api/uploads/trails/") and client.get(url).data == PNG

    url2 = upload(token).json["trail"]["imageUrl"]
    assert client.get(url).status_code == 404  # nova slika brise staru

    r = client.delete(f"/api/trails/{trail_id}/image", headers=auth(token))
    assert r.json["trail"]["imageUrl"] is None
    assert client.get(url2).status_code == 404

    # brisanje staze brise i sliku
    url3 = upload(token).json["trail"]["imageUrl"]
    client.delete(f"/api/trails/{trail_id}", headers=auth(token))
    assert client.get(url3).status_code == 404


def test_masiv_bez_obzira_na_velika_mala_slova(client):
    _, token = make_user(client, "autor@test.com", role="AUTOR")
    create(client, token, mountain="Kopaonik")
    druga = create(client, token, name="Druga staza", mountain="  kopaonik ").json["trail"]
    assert druga["mountain"] == "Kopaonik"  # uzima postojeci naziv
    create(client, token, name="Treca staza", mountain="Stara   planina")

    assert client.get("/api/trails/mountains").json["mountains"] == ["Kopaonik", "Stara planina"]
    assert client.get("/api/trails?mountain=KOPAONIK").json["total"] == 2

    # autor jedine staze sme da promeni pisanje svog masiva
    r = client.put(f"/api/trails/{druga['id']}", json={**TRAIL, "mountain": "KOPAONIK"}, headers=auth(token))
    assert r.json["trail"]["mountain"] == "Kopaonik"  # druga staza vec koristi "Kopaonik"


def test_pretraga_procenat_i_donja_crta_nisu_dzokeri(client):
    _, token = make_user(client, "autor@test.com", role="AUTOR")
    create(client, token, name="Staza 100% lepa")
    create(client, token, name="Staza 1000 lepa")
    create(client, token, name="Staza_sa_crtom")
    create(client, token, name="Staza sa crtom")

    assert client.get("/api/trails", query_string={"q": "100%"}).json["total"] == 1
    assert client.get("/api/trails", query_string={"q": "_sa_"}).json["total"] == 1
    assert client.get("/api/trails", query_string={"q": "%"}).json["total"] == 1


def test_vreme_je_utc_sa_z(client):
    _, token = make_user(client, "autor@test.com", role="AUTOR")
    trail = create(client, token).json["trail"]
    assert trail["createdAt"].endswith("Z") and trail["updatedAt"].endswith("Z")
