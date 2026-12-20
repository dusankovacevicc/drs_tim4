from functools import wraps

from flask import g, jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from ..extensions import db
from ..models import User


def role_required(*roles):
    """Pusta zahtev samo prijavljenom korisniku sa nekom od datih uloga.

    Uloga se cita iz baze, a ne iz tokena: kad admin odobri zahtev za autora ili
    obrise nalog, to vazi odmah, bez ponovne prijave. Korisnik je posle u g.current_user.
    Bez argumenata (@role_required()) samo proverava da je korisnik prijavljen i da postoji.
    """
    allowed = {r.value if hasattr(r, "value") else str(r) for r in roles}

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user = db.session.get(User, int(get_jwt_identity()))
            if not user:
                return jsonify(message="Korisnik ne postoji."), 401
            if allowed and user.role.value not in allowed:
                return jsonify(message="Nemate dozvolu za ovu akciju."), 403
            g.current_user = user
            return fn(*args, **kwargs)

        return wrapper

    return decorator
