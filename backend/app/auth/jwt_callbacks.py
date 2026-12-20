from flask import jsonify

from ..extensions import jwt
from .service import is_blacklisted


@jwt.token_in_blocklist_loader
def check_blacklist(_header, payload):
    """Odjavljen token (logout) se odbija dok ne istekne."""
    return is_blacklisted(payload["jti"])


@jwt.revoked_token_loader
def revoked(_header, _payload):
    return jsonify(message="Odjavljeni ste. Prijavite se ponovo."), 401


@jwt.expired_token_loader
def expired(_header, _payload):
    return jsonify(message="Sesija je istekla. Prijavite se ponovo."), 401


@jwt.unauthorized_loader
def missing(_reason):
    return jsonify(message="Potrebna je prijava."), 401


@jwt.invalid_token_loader
def invalid(_reason):
    return jsonify(message="Neispravan token."), 401
