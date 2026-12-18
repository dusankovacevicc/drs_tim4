from flask import jsonify, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import User
from . import auth_bp
from .service import block_seconds_left, register_failed_attempt, reset_failed_attempts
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
    except IntegrityError: 
        db.session.rollback()
        return jsonify(message="Neispravni podaci.",
                       errors={"email": "Nalog sa ovim imejlom vec postoji."}), 409
    return jsonify(user=user.to_dict()), 201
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
            message=f"Previse neuspesnih pokusaja. Pokusajte ponovo za {left // 60 + 1} min.",
            blockedSeconds=left,
        ), 429

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        remaining, blocked = register_failed_attempt(email)
        if blocked:
            return jsonify(
                message=f"Nalog je privremeno blokiran na {blocked // 60} min.",
                blockedSeconds=blocked,
            ), 429
        return jsonify(message="Pogresan imejl ili lozinka.", attemptsLeft=remaining), 401

    reset_failed_attempts(email)
    token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role.value},
    )
    return jsonify(accessToken=token, user=user.to_dict()), 200

@auth_bp.get("/me")
@jwt_required()
def me():
    user = db.session.get(User, int(get_jwt_identity()))
    if not user:  # nalog obrisan u medjuvremenu
        return jsonify(message="Korisnik ne postoji."), 404
    return jsonify(user=user.to_dict()), 200