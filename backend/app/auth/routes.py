from flask import g, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt, jwt_required
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import User
from . import auth_bp
from .decorators import role_required
from .service import (
    block_seconds_left,
    blacklist_token,
    minutes_rounded_up,
    register_failed_attempt,
    reset_failed_attempts,
)
from .validators import validate_registration


@auth_bp.post("/register")
def register():
    errors, data = validate_registration(request.get_json(silent=True))
    if errors:
        return jsonify(message="Neispravni podaci.", errors=errors), 400

    if User.query.filter_by(email=data["email"]).first():
        return jsonify(message="Neispravni podaci.",
                       errors={"email": "Nalog sa ovim imejlom vec postoji."}), 409

    password = data.pop("password")
    user = User(**data)  # uloga je po defaultu PLANINAR
    user.set_password(password)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:  # dve istovremene registracije sa istim imejlom
        db.session.rollback()
        return jsonify(message="Neispravni podaci.",
                       errors={"email": "Nalog sa ovim imejlom vec postoji."}), 409
    return jsonify(user=user.to_dict()), 201


@auth_bp.post("/login")
def login():
    body = request.get_json(silent=True)
    body = body if isinstance(body, dict) else {}
    email = str(body.get("email", "")).strip().lower()
    password = str(body.get("password", ""))

    if not email or not password:
        return jsonify(message="Unesite imejl i lozinku."), 400

    left = block_seconds_left(email)
    if left:
        return jsonify(
            message=f"Previse neuspesnih pokusaja. Pokusajte ponovo za {minutes_rounded_up(left)} min.",
            blockedSeconds=left,
        ), 429

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        remaining, blocked = register_failed_attempt(email)
        if blocked:
            return jsonify(
                message=f"Nalog je privremeno blokiran na {minutes_rounded_up(blocked)} min.",
                blockedSeconds=blocked,
            ), 429
        return jsonify(message="Pogresan imejl ili lozinka.", attemptsLeft=remaining), 401

    reset_failed_attempts(email)
    token = create_access_token(identity=str(user.id))
    return jsonify(accessToken=token, user=user.to_dict()), 200


@auth_bp.post("/logout")
@jwt_required()
def logout():
    claims = get_jwt()
    blacklist_token(claims["jti"], claims["exp"])
    return jsonify(message="Uspesno ste se odjavili."), 200


@auth_bp.get("/me")
@role_required()  # 401 i za obrisan nalog, pa ga frontend odjavi kao za istekao token
def me():
    return jsonify(user=g.current_user.to_dict()), 200