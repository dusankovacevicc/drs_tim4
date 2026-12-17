from flask import jsonify, request

from ..extensions import db
from ..models import User
from . import auth_bp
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
    db.session.commit()
    return jsonify(user=user.to_dict()), 201