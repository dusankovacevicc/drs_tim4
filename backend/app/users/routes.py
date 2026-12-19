from flask import g, jsonify, request
from sqlalchemy.exc import IntegrityError

from ..auth.decorators import role_required
from ..extensions import db
from ..models import User
from ..uploads import UploadError, delete_image, save_image
from . import users_bp
from .validators import validate_profile


@users_bp.put("/me")
@role_required()
def update_profile():
    user = g.current_user
    errors, data = validate_profile(request.get_json(silent=True))
    if errors:
        return jsonify(message="Neispravni podaci.", errors=errors), 400

    if data["email"] != user.email and User.query.filter_by(email=data["email"]).first():
        return jsonify(message="Neispravni podaci.",
                       errors={"email": "Nalog sa ovim imejlom vec postoji."}), 409

    new_password = data.pop("new_password")
    current_password = data.pop("current_password")
    if new_password:
        if not user.check_password(current_password):
            return jsonify(message="Neispravni podaci.",
                           errors={"currentPassword": "Pogresna lozinka."}), 400
        user.set_password(new_password)

    for field, value in data.items():
        setattr(user, field, value)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(message="Neispravni podaci.",
                       errors={"email": "Nalog sa ovim imejlom vec postoji."}), 409
    return jsonify(user=user.to_dict()), 200


@users_bp.post("/me/image")
@role_required()
def upload_profile_image():
    user = g.current_user
    try:
        url = save_image(request.files.get("image"), "profiles")
    except UploadError as e:
        return jsonify(message=str(e)), 400

    old = user.profile_image_url
    user.profile_image_url = url
    db.session.commit()
    delete_image(old)
    return jsonify(user=user.to_dict()), 200


@users_bp.delete("/me/image")
@role_required()
def delete_profile_image():
    user = g.current_user
    old = user.profile_image_url
    user.profile_image_url = None
    db.session.commit()
    delete_image(old)
    return jsonify(user=user.to_dict()), 200

