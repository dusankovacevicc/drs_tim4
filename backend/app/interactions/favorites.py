from flask import g, jsonify, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from sqlalchemy.exc import IntegrityError

from ..auth.decorators import role_required
from ..extensions import db
from ..models import FavoriteTrail, Trail
from . import interactions_bp

DEFAULT_PER_PAGE = 12
MAX_PER_PAGE = 50


def favorite_summary(trail_id, user_id=None):
    """{"count": 7, "isFavorite": true}; isFavorite je None za neprijavljenog."""
    count = FavoriteTrail.query.filter_by(trail_id=trail_id).count()
    is_favorite = None
    if user_id is not None:
        is_favorite = FavoriteTrail.query.filter_by(trail_id=trail_id, user_id=user_id).first() is not None
    return {"count": count, "isFavorite": is_favorite}


def _trail_or_404(trail_id):
    trail = db.session.get(Trail, trail_id)
    if not trail:
        return None, (jsonify(message="Staza ne postoji."), 404)
    return trail, None


def _int_arg(name, default):
    try:
        return int(request.args.get(name, default))
    except (TypeError, ValueError):
        return default


@interactions_bp.get("/favorites")
@role_required()
def my_favorites():
    """Moje omiljene staze, poslednje dodata prva. Strane: page, perPage."""
    page = max(_int_arg("page", 1), 1)
    per_page = min(max(_int_arg("perPage", DEFAULT_PER_PAGE), 1), MAX_PER_PAGE)
    result = (Trail.query.join(FavoriteTrail, FavoriteTrail.trail_id == Trail.id)
              .filter(FavoriteTrail.user_id == g.current_user.id)
              .order_by(FavoriteTrail.created_at.desc(), FavoriteTrail.id.desc())
              .paginate(page=page, per_page=per_page, error_out=False))
    return jsonify(
        trails=[t.to_summary() for t in result.items],
        total=result.total,
        page=result.page,
        pages=result.pages,
    ), 200


@interactions_bp.get("/<int:trail_id>/favorite")
def get_favorite(trail_id):
    """Javno: koliko korisnika ima stazu u omiljenim; prijavljenom i da li je kod njega."""
    _, err = _trail_or_404(trail_id)
    if err:
        return err
    verify_jwt_in_request(optional=True)
    identity = get_jwt_identity()
    return jsonify(favorite=favorite_summary(trail_id, int(identity) if identity else None)), 200


@interactions_bp.put("/<int:trail_id>/favorite")
@role_required()
def add_favorite(trail_id):
    """Dodaje stazu u omiljene; ako je vec tu, ne menja nista."""
    trail, err = _trail_or_404(trail_id)
    if err:
        return err
    user = g.current_user
    if trail.author_id == user.id:
        return jsonify(message="Svoju stazu ne mozete dodati u omiljene."), 403
    if not FavoriteTrail.query.filter_by(trail_id=trail_id, user_id=user.id).first():
        db.session.add(FavoriteTrail(trail_id=trail_id, user_id=user.id))
        try:
            db.session.commit()
        except IntegrityError:  # dva istovremena klika: drugi zatekne vec dodatu
            db.session.rollback()
    return jsonify(favorite=favorite_summary(trail_id, user.id)), 200


@interactions_bp.delete("/<int:trail_id>/favorite")
@role_required()
def remove_favorite(trail_id):
    """Uklanja stazu iz omiljenih (ako je bila tu)."""
    _, err = _trail_or_404(trail_id)
    if err:
        return err
    FavoriteTrail.query.filter_by(trail_id=trail_id, user_id=g.current_user.id).delete()
    db.session.commit()
    return jsonify(favorite=favorite_summary(trail_id, g.current_user.id)), 200
