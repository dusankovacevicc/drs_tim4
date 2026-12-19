from app.extensions import db
from app.models import Role, User

PASSWORD = "Lozinka123"


def make_user(client, email, role=None, first="Pera"):
    """Registruje korisnika (po potrebi mu menja ulogu) i vraca (user_id, token)."""
    body = {
        "firstName": first, "lastName": "Peric", "email": email, "password": PASSWORD,
        "birthDate": "2000-05-10", "gender": "MUSKI", "country": "Srbija",
        "street": "Bulevar", "streetNumber": "12",
    }
    user_id = client.post("/api/auth/register", json=body).json["user"]["id"]
    if role:
        user = db.session.get(User, user_id)
        user.role = Role[role]
        db.session.commit()
    token = client.post("/api/auth/login", json={"email": email, "password": PASSWORD}).json["accessToken"]
    return user_id, token


def auth(token):
    return {"Authorization": f"Bearer {token}"}
