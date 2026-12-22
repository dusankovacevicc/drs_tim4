from flask import g, jsonify, request
from sqlalchemy import or_

from ..auth.decorators import role_required
from ..emails import send_email
from ..extensions import db
from ..models import Role, RoleRequest, RoleRequestStatus, Trail, TrailComment, User
from ..models.comment import comment_image_urls
from ..models.user import _utcnow
from ..realtime import emit_to_admins, emit_to_user
from ..uploads import delete_image
from . import admin_bp


@admin_bp.get("/users")
@role_required(Role.ADMIN)
def list_users():
    query = User.query
    role = request.args.get("role", "").upper()
    if role:
        if role not in Role.__members__:
            return jsonify(message="Nepoznata uloga."), 400
        query = query.filter(User.role == Role[role])
    q = request.args.get("q", "").strip()
    if q:
        like = f"%{q}%"
        query = query.filter(or_(User.first_name.ilike(like), User.last_name.ilike(like),
                                 User.email.ilike(like)))
    users = query.order_by(User.created_at.desc(), User.id.desc()).all()
    return jsonify(users=[u.to_dict() for u in users]), 200


@admin_bp.delete("/users/<int:user_id>")
@role_required(Role.ADMIN)
def delete_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify(message="Korisnik ne postoji."), 404
    if user.id == g.current_user.id:
        return jsonify(message="Ne mozete obrisati sopstveni nalog."), 400
    if user.role == Role.ADMIN:
        return jsonify(message="Nalog administratora se ne moze obrisati."), 400

    # Staze brise baza zajedno sa nalogom (ondelete=CASCADE), zahteve brisemo mi,
    # a slike (profilna i slike staza) sklanjamo sa diska posle commit-a
    images = [user.profile_image_url]
    images += [url for (url,) in db.session.query(Trail.image_url).filter(Trail.author_id == user.id)]
    # slike njegovih komentara i komentara drugih na njegovim stazama
    own_trail_ids = db.session.query(Trail.id).filter(Trail.author_id == user.id)
    images += comment_image_urls(or_(TrailComment.user_id == user.id, TrailComment.trail_id.in_(own_trail_ids)))
    pending_ids = [rid for (rid,) in db.session.query(RoleRequest.id).filter_by(
        user_id=user.id, status=RoleRequestStatus.PENDING)]
    RoleRequest.query.filter_by(user_id=user.id).delete()
    db.session.delete(user)
    db.session.commit()
    for url in images:
        delete_image(url)

    emit_to_user(user_id, "account:deleted", {})
    for rid in pending_ids:  # da nestane iz liste zahteva kod ostalih admina
        emit_to_admins("role_request:removed", {"id": rid})
    return "", 204


@admin_bp.get("/role-requests")
@role_required(Role.ADMIN)
def list_role_requests():
    status = request.args.get("status", "PENDING").upper()
    query = RoleRequest.query
    if status != "ALL":
        if status not in RoleRequestStatus.__members__:
            return jsonify(message="Nepoznat status."), 400
        query = query.filter(RoleRequest.status == RoleRequestStatus[status])
    reqs = query.order_by(RoleRequest.created_at.desc(), RoleRequest.id.desc()).all()
    return jsonify(requests=[r.to_dict(with_user=True) for r in reqs]), 200


def _decide(request_id, approve, reason=None):
    # Zakljucava zahtev: dva admina ne mogu istovremeno da odluce o istom zahtevu
    req = db.session.query(RoleRequest).filter_by(id=request_id).with_for_update().first()
    if not req:
        return jsonify(message="Zahtev ne postoji."), 404
    if req.status != RoleRequestStatus.PENDING:
        return jsonify(message="O ovom zahtevu je vec odluceno."), 409

    req.status = RoleRequestStatus.APPROVED if approve else RoleRequestStatus.REJECTED
    req.rejection_reason = None if approve else reason
    req.decided_at = _utcnow()
    req.decided_by_id = g.current_user.id
    user = req.user
    if approve and user.role == Role.PLANINAR:
        user.role = Role.AUTOR
    db.session.commit()

    data = req.to_dict(with_user=True)
    emit_to_admins("role_request:decided", data)  # i ostalim adminima nestaje sa liste
    emit_to_user(user.id, "role_request:decided", {**req.to_dict(), "role": user.role.value})
    _send_decision_email(user, req)
    return jsonify(request=data), 200


def _send_decision_email(user, req):
    if req.status == RoleRequestStatus.APPROVED:
        subject = "Zahtev za ulogu autora je odobren"
        body = (f"Zdravo {user.first_name},\n\n"
                "vas zahtev za ulogu autora je odobren. Od sada mozete da objavljujete planinarske staze.")
    else:
        subject = "Zahtev za ulogu autora je odbijen"
        body = (f"Zdravo {user.first_name},\n\n"
                f"vas zahtev za ulogu autora je odbijen.\nRazlog: {req.rejection_reason}")
    send_email(user.email, subject, body)


@admin_bp.post("/role-requests/<int:request_id>/approve")
@role_required(Role.ADMIN)
def approve(request_id):
    return _decide(request_id, approve=True)


@admin_bp.post("/role-requests/<int:request_id>/reject")
@role_required(Role.ADMIN)
def reject(request_id):
    body = request.get_json(silent=True)
    body = body if isinstance(body, dict) else {}
    reason = "" if body.get("reason") is None else str(body["reason"]).strip()
    if len(reason) < 3:
        return jsonify(message="Neispravni podaci.",
                       errors={"reason": "Unesite razlog odbijanja (bar 3 karaktera)."}), 400
    if len(reason) > 500:
        return jsonify(message="Neispravni podaci.", errors={"reason": "Najvise 500 karaktera."}), 400
    return _decide(request_id, approve=False, reason=reason)
