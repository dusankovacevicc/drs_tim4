from flask import jsonify

from app.auth.decorators import role_required
from app.extensions import db, redis_client
from app.models import Role, User

USER = {
    "firstName": "Pera", "lastName": "Peric", "email": "pera@test.com", "password": "Lozinka123",
    "birthDate": "2000-05-10", "gender": "MUSKI", "country": "Srbija", "street": "Bulevar", "streetNumber": "12",
}


def register_and_login(client, **overrides):
    data = {**USER, **overrides}
    client.post("/api/auth/register", json=data)
    r = client.post("/api/auth/login", json={"email": data["email"], "password": data["password"]})
    return {"Authorization": f"Bearer {r.json['accessToken']}"}


# --- registracija ---

def test_registracija(client):
    r = client.post("/api/auth/register", json=USER)
    assert r.status_code == 201
    user = r.json["user"]
    assert user["role"] == "PLANINAR"
    assert "password" not in user and "passwordHash" not in user
    assert user["createdAt"].endswith("Z")


def test_registracija_isti_imejl(client):
    client.post("/api/auth/register", json=USER)
    r = client.post("/api/auth/register", json={**USER, "email": "PERA@test.com"})
    assert r.status_code == 409


def test_registracija_neispravni_podaci(client):
    r = client.post("/api/auth/register", json={**USER, "email": "los", "password": "kratka",
                                                "birthDate": "2999-01-01", "gender": "X", "streetNumber": None})
    assert r.status_code == 400
    assert set(r.json["errors"]) >= {"email", "password", "birthDate", "gender", "streetNumber"}


def test_lozinka_se_cuva_hesirana(app, client):
    client.post("/api/auth/register", json=USER)
    user = User.query.filter_by(email="pera@test.com").one()
    assert user.password_hash != USER["password"]
    assert user.check_password(USER["password"])


# --- login i /me ---

def test_login_i_me(client):
    h = register_and_login(client)
    r = client.get("/api/auth/me", headers=h)
    assert r.status_code == 200
    assert r.json["user"]["email"] == "pera@test.com"


def test_me_bez_tokena(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_sa_losim_tokenom(client):
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer abc.def.ghi"}).status_code == 401


def test_me_za_obrisan_nalog_vraca_401(app, client):
    h = register_and_login(client)
    db.session.delete(User.query.filter_by(email="pera@test.com").one())
    db.session.commit()
    assert client.get("/api/auth/me", headers=h).status_code == 401


# --- logout ---

def test_logout_opoziva_token(client):
    h = register_and_login(client)
    assert client.post("/api/auth/logout", headers=h).status_code == 200
    r = client.get("/api/auth/me", headers=h)
    assert r.status_code == 401
    assert "Odjavljeni" in r.json["message"]


def test_logout_kljuc_ima_ttl(client):
    h = register_and_login(client)
    client.post("/api/auth/logout", headers=h)
    keys = redis_client.keys("auth:blacklist:*")
    assert len(keys) == 1
    assert 0 < redis_client.ttl(keys[0]) <= 3600


def test_logout_ne_dira_druge_sesije(client):
    h1 = register_and_login(client)
    r = client.post("/api/auth/login", json={"email": USER["email"], "password": USER["password"]})
    h2 = {"Authorization": f"Bearer {r.json['accessToken']}"}
    client.post("/api/auth/logout", headers=h1)
    assert client.get("/api/auth/me", headers=h2).status_code == 200


def test_logout_bez_tokena(client):
    assert client.post("/api/auth/logout").status_code == 401


# --- role_required ---

def _add_protected_routes(app):
    @app.get("/test/admin")
    @role_required("ADMIN")
    def admin_only():
        return jsonify(ok=True)

    @app.get("/test/autor")
    @role_required("AUTOR", "ADMIN")
    def autor_or_admin():
        return jsonify(ok=True)


def _set_role(email, role):
    user = User.query.filter_by(email=email).one()
    user.role = role
    db.session.commit()


def test_role_required(app):
    _add_protected_routes(app)
    client = app.test_client()
    h = register_and_login(client)

    assert client.get("/test/admin").status_code == 401
    assert client.get("/test/admin", headers=h).status_code == 403
    assert client.get("/test/autor", headers=h).status_code == 403

    _set_role("pera@test.com", Role.AUTOR)
    assert client.get("/test/autor", headers=h).status_code == 200
    assert client.get("/test/admin", headers=h).status_code == 403

    _set_role("pera@test.com", Role.ADMIN)
    assert client.get("/test/admin", headers=h).status_code == 200
    assert client.get("/test/autor", headers=h).status_code == 200


def test_promena_uloge_vazi_odmah_sa_starim_tokenom(app):
    """Luka: kad admin odobri autora, ne sme da ceka istek tokena."""
    _add_protected_routes(app)
    client = app.test_client()
    h = register_and_login(client)  # token izdat dok je bio PLANINAR
    _set_role("pera@test.com", Role.AUTOR)
    assert client.get("/test/autor", headers=h).status_code == 200
    assert client.get("/api/auth/me", headers=h).json["user"]["role"] == "AUTOR"


def test_role_required_posle_logouta(app):
    _add_protected_routes(app)
    client = app.test_client()
    h = register_and_login(client)
    _set_role("pera@test.com", Role.ADMIN)
    client.post("/api/auth/logout", headers=h)
    assert client.get("/test/admin", headers=h).status_code == 401


# --- javni profil ---

def test_to_public_dict_bez_privatnih_podataka(app, client):
    client.post("/api/auth/register", json=USER)
    public = User.query.filter_by(email="pera@test.com").one().to_public_dict()
    for privatno in ("email", "street", "streetNumber", "birthDate", "country", "gender"):
        assert privatno not in public
    assert public["firstName"] == "Pera" and public["createdAt"].endswith("Z")


# --- flask create-admin ---

def test_create_admin_novi(app):
    r = app.test_cli_runner().invoke(args=["create-admin", "--email", "admin@test.com", "--password", "Admin1234"])
    assert r.exit_code == 0, r.output
    admin = User.query.filter_by(email="admin@test.com").one()
    assert admin.role == Role.ADMIN and admin.check_password("Admin1234")


def test_create_admin_unapredi_postojeceg(app, client):
    client.post("/api/auth/register", json=USER)
    r = app.test_cli_runner().invoke(args=["create-admin", "--email", "pera@test.com", "--password", "nebitno"])
    assert r.exit_code == 0, r.output
    user = User.query.filter_by(email="pera@test.com").one()
    assert user.role == Role.ADMIN and user.check_password(USER["password"])  # lozinka ostaje stara
    assert "Lozinka nije promenjena" in r.output


def test_create_admin_slaba_lozinka(app):
    """Isto pravilo kao kod registracije: bar 8 karaktera, slovo i cifra."""
    for weak in ("12345678", "abcdefgh", "Kratka1"):
        r = app.test_cli_runner().invoke(args=["create-admin", "--email", "admin@test.com", "--password", weak])
        assert r.exit_code != 0 and "bar jedno slovo i bar jednu cifru" in r.output
    assert User.query.filter_by(email="admin@test.com").first() is None


def test_create_admin_predugacko_ime(app):
    r = app.test_cli_runner().invoke(args=["create-admin", "--email", "admin@test.com", "--password", "Admin1234",
                                           "--first-name", "A" * 51])
    assert r.exit_code != 0 and User.query.filter_by(email="admin@test.com").first() is None