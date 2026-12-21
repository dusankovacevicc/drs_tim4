from flask import g, jsonify, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from ..auth.decorators import role_required
from ..extensions import db
from ..models import Trail, TrailRating
from . import interactions_bp


def rating_summary(trail_id, user_id=None):
    """{"average": 4.33, "count": 3, "mine": 5}; average je None dok niko nije ocenio."""
    average, count = (db.session.query(func.avg(TrailRating.value), func.count(TrailRating.id))
                      .filter(TrailRating.trail_id == trail_id).one())
    mine = None
    if user_id is not None:
        mine = (db.session.query(TrailRating.value)
                .filter_by(trail_id=trail_id, user_id=user_id).scalar())
    return {
        "average": round(float(average), 2) if average is not None else None,
        "count": count,
        "mine": mine,
    }


def _rating_value(data):
    """Ceo broj od 1 do 5 (prihvata i "4"); inace None."""
    value = data.get("value") if isinstance(data, dict) else None
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value)
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 5:
        return None
    return value


def _trail_or_404(trail_id):
    trail = db.session.get(Trail, trail_id)
    if not trail:
        return None, (jsonify(message="Staza ne postoji."), 404)
    return trail, None


@interactions_bp.get("/<int:trail_id>/rating")
def get_rating(trail_id):
    """Javno: prosek i broj ocena. Ako je korisnik prijavljen, i njegova ocena."""
    _, err = _trail_or_404(trail_id)
    if err:
        return err
    verify_jwt_in_request(optional=True)
    identity = get_jwt_identity()
    return jsonify(rating=rating_summary(trail_id, int(identity) if identity else None)), 200


@interactions_bp.put("/<int:trail_id>/rating")
@role_required()
def rate_trail(trail_id):
    """Daje ili menja svoju ocenu: {"value": 1-5}."""
    trail, err = _trail_or_404(trail_id)
    if err:
        return err
    user = g.current_user
    if trail.author_id == user.id:
        return jsonify(message="Ne mozete oceniti svoju stazu."), 403
    value = _rating_value(request.get_json(silent=True))
    if value is None:
        return jsonify(message="Neispravni podaci.", errors={"value": "Ocena mora biti ceo broj od 1 do 5."}), 400

    rating = TrailRating.query.filter_by(trail_id=trail_id, user_id=user.id).first()
    if rating:
        rating.value = value
    else:
        db.session.add(TrailRating(trail_id=trail_id, user_id=user.id, value=value))
    try:
        db.session.commit()
    except IntegrityError:
        # Dva istovremena zahteva istog korisnika: drugi zatekne vec upisanu ocenu, pa je samo menja
        db.session.rollback()
        TrailRating.query.filter_by(trail_id=trail_id, user_id=user.id).update({"value": value})
        db.session.commit()
    return jsonify(rating=rating_summary(trail_id, user.id)), 200


@interactions_bp.delete("/<int:trail_id>/rating")
@role_required()
def delete_rating(trail_id):
    """Povlaci svoju ocenu (ako je ima)."""
    _, err = _trail_or_404(trail_id)
    if err:
        return err
    TrailRating.query.filter_by(trail_id=trail_id, user_id=g.current_user.id).delete()
    db.session.commit()
    return jsonify(rating=rating_summary(trail_id, g.current_user.id)), 200
