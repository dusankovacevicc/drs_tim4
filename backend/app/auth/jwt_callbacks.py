from flask import jsonify

from ..extensions import jwt


@jwt.expired_token_loader
def expired(_header, _payload):
    return jsonify(message="Sesija je istekla. Prijavite se ponovo."), 401


@jwt.unauthorized_loader
def missing(_reason):
    return jsonify(message="Potrebna je prijava."), 401


@jwt.invalid_token_loader
def invalid(_reason):
    return jsonify(message="Neispravan token."), 401