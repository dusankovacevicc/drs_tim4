from app.auth.service import minutes_rounded_up, register_failed_attempt
from app.extensions import redis_client

USER = {
    "firstName": "Pera", "lastName": "Peric", "email": "pera@test.com", "password": "Lozinka123",
    "birthDate": "2000-05-10", "gender": "MUSKI", "country": "Srbija", "street": "Bulevar", "streetNumber": "12",
}
GOOD = {"email": "pera@test.com", "password": "Lozinka123"}
BAD = {"email": "pera@test.com", "password": "pogresna1"}


def login(client, body):
    return client.post("/api/auth/login", json=body)


def test_blokada_posle_tri_pokusaja(client):
    client.post("/api/auth/register", json=USER)
    assert login(client, BAD).json["attemptsLeft"] == 2
    assert login(client, BAD).json["attemptsLeft"] == 1
    r = login(client, BAD)
    assert r.status_code == 429
    assert r.json["blockedSeconds"] == 900
    # blokiran je i sa tacnom lozinkom
    assert login(client, GOOD).status_code == 429
    assert 0 < redis_client.ttl("auth:block:pera@test.com") <= 900


def test_uspesan_login_resetuje_brojac(client):
    client.post("/api/auth/register", json=USER)
    login(client, BAD)
    login(client, BAD)
    assert login(client, GOOD).status_code == 200
    # brojac krece ispocetka
    assert login(client, BAD).json["attemptsLeft"] == 2


def test_nepostojeci_imejl_se_takodje_broji(client):
    nobody = {"email": "nema@test.com", "password": "nesto123"}
    login(client, nobody)
    login(client, nobody)
    assert login(client, nobody).status_code == 429


def test_istek_blokade(client):
    client.post("/api/auth/register", json=USER)
    for _ in range(3):
        login(client, BAD)
    redis_client.delete("auth:block:pera@test.com")  # kao da je TTL istekao
    assert login(client, GOOD).status_code == 200


def test_veliko_slovo_u_imejlu_je_isti_nalog(client):
    client.post("/api/auth/register", json=USER)
    for _ in range(3):
        login(client, {"email": "PERA@test.com", "password": "pogresna1"})
    assert login(client, GOOD).status_code == 429


def test_neispravno_telo_vraca_400(client):
    assert client.post("/api/auth/login", json=[1, 2]).status_code == 400
    assert client.post("/api/auth/login", json="tekst").status_code == 400


def test_istovremeni_pokusaji_ne_probijaju_limit(app):
    """Luka: 10 zahteva u isto vreme prodju proveru blokade pre nego sto iko upise neuspeh.
    Simuliramo to pozivanjem samo brojaca, bez provere blokade: samo prva 2 smeju da prodju kao 401."""
    results = [register_failed_attempt("pera@test.com") for _ in range(10)]
    not_blocked = [remaining for remaining, blocked in results if not blocked]
    assert not_blocked == [2, 1]
    assert redis_client.ttl("auth:block:pera@test.com") > 0


def test_minuti_u_poruci(client):
    assert [minutes_rounded_up(s) for s in (900, 899, 61, 60, 1)] == [15, 15, 2, 1, 1]
    client.post("/api/auth/register", json=USER)
    for _ in range(3):
        r = login(client, BAD)
    assert "15 min" in r.json["message"]
    assert "15 min" in login(client, GOOD).json["message"]  # odmah posle: i dalje 15, ne 16
