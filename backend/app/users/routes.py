from flask import g, jsonify, request
from sqlalchemy.exc import IntegrityError

from ..auth.decorators import role_required
from ..extensions import db
from ..models import Role, RoleRequest, RoleRequestStatus, User
from ..realtime import emit_to_admins
from ..uploads import UploadError, delete_image, save_image
from . import users_bp
from .validators import validate_profile, validate_role_request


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


def _latest_request(user_id):
    return (RoleRequest.query.filter_by(user_id=user_id)
            .order_by(RoleRequest.created_at.desc(), RoleRequest.id.desc()).first())


@users_bp.get("/me/role-request")
@role_required()
def my_role_request():
    req = _latest_request(g.current_user.id)
    return jsonify(request=req.to_dict() if req else None), 200


@users_bp.post("/me/role-request")
@role_required(Role.PLANINAR)
def create_role_request():
    user = g.current_user
    errors, message = validate_role_request(request.get_json(silent=True))
    if errors:
        return jsonify(message="Neispravni podaci.", errors=errors), 400

    # Zakljucava red korisnika do commit-a: dva istovremena zahteva ne mogu oba da produ proveru
    db.session.query(User).filter_by(id=user.id).with_for_update().one()
    pending = RoleRequest.query.filter_by(user_id=user.id, status=RoleRequestStatus.PENDING).first()
    if pending:
        return jsonify(message="Vec imate zahtev koji ceka odluku."), 409

    req = RoleRequest(user_id=user.id, message=message)
    db.session.add(req)
    db.session.commit()

    emit_to_admins("role_request:new", req.to_dict(with_user=True))
    return jsonify(request=req.to_dict()), 201
