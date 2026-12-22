from flask import g, jsonify, request
from sqlalchemy import func

from ..auth.decorators import role_required
from ..extensions import db
from ..models import Difficulty, Role, Trail, TrailComment, TrailStep, TrailType
from ..models.comment import comment_image_urls
from ..uploads import UploadError, delete_image, save_image
from . import trails_bp
from .validators import validate_trail

DEFAULT_PER_PAGE = 12
MAX_PER_PAGE = 50


def _get_trail_or_404(trail_id):
    trail = db.session.get(Trail, trail_id)
    if not trail:
        return None, (jsonify(message="Staza ne postoji."), 404)
    return trail, None


def _get_own_trail(trail_id):
    """Staza koju sme da menja/brise samo korisnik koji ju je objavio."""
    trail, err = _get_trail_or_404(trail_id)
    if err:
        return None, err
    if trail.author_id != g.current_user.id:
        return None, (jsonify(message="Samo autor staze moze da je menja ili brise."), 403)
    return trail, None


def _like_pattern(text):
    """"%tekst%" za ILIKE; korisnikovi % i _ se traze doslovno, nisu dzokeri."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _canonical_mountain(name, exclude_id=None):
    """Ako masiv vec postoji (bez obzira na velika/mala slova), koristi postojeci naziv.

    Tako "kopaonik" i "Kopaonik" ne postaju dva masiva u filteru.
    """
    query = db.session.query(Trail.mountain).filter(func.lower(Trail.mountain) == name.lower())
    if exclude_id is not None:
        query = query.filter(Trail.id != exclude_id)
    existing = query.order_by(Trail.id).first()
    return existing[0] if existing else name


def _apply(trail, data):
    steps = data.pop("steps")
    data["mountain"] = _canonical_mountain(data["mountain"], exclude_id=trail.id)
    for column, value in data.items():
        setattr(trail, column, value)
    trail.steps = [TrailStep(position=i, description=text) for i, text in enumerate(steps, start=1)]


def _int_arg(name, default):
    try:
        return int(request.args.get(name, default))
    except (TypeError, ValueError):
        return default


@trails_bp.get("")
def list_trails():
    """Lista staza (javna). Filteri: q, mountain, difficulty, trailType, authorId; strane: page, perPage."""
    query = Trail.query

    q = request.args.get("q", "").strip()
    if q:
        query = query.filter(Trail.name.ilike(_like_pattern(q), escape="\\"))
    mountain = request.args.get("mountain", "").strip()
    if mountain:
        query = query.filter(func.lower(Trail.mountain) == mountain.lower())
    difficulty = request.args.get("difficulty", "").strip().upper()
    if difficulty in Difficulty.__members__:
        query = query.filter(Trail.difficulty == Difficulty[difficulty])
    trail_type = request.args.get("trailType", "").strip().upper()
    if trail_type in TrailType.__members__:
        query = query.filter(Trail.trail_type == TrailType[trail_type])
    author_id = _int_arg("authorId", None)
    if author_id:
        query = query.filter(Trail.author_id == author_id)

    page = max(_int_arg("page", 1), 1)
    per_page = min(max(_int_arg("perPage", DEFAULT_PER_PAGE), 1), MAX_PER_PAGE)
    result = query.order_by(Trail.created_at.desc(), Trail.id.desc()) \
        .paginate(page=page, per_page=per_page, error_out=False)
    return jsonify(
        trails=[t.to_summary() for t in result.items],
        total=result.total,
        page=result.page,
        pages=result.pages,
    ), 200


@trails_bp.get("/mountains")
def list_mountains():
    """Planinski masivi za koje postoji bar jedna staza (za filter na listi)."""
    rows = db.session.query(Trail.mountain).distinct().order_by(Trail.mountain).all()
    return jsonify(mountains=[r[0] for r in rows]), 200


@trails_bp.get("/<int:trail_id>")
def get_trail(trail_id):
    trail, err = _get_trail_or_404(trail_id)
    if err:
        return err
    return jsonify(trail=trail.to_dict()), 200


@trails_bp.post("")
@role_required(Role.AUTOR)
def create_trail():
    errors, data = validate_trail(request.get_json(silent=True))
    if errors:
        return jsonify(message="Neispravni podaci.", errors=errors), 400

    trail = Trail(author_id=g.current_user.id)
    _apply(trail, data)
    db.session.add(trail)
    db.session.commit()
    return jsonify(trail=trail.to_dict()), 201


@trails_bp.put("/<int:trail_id>")
@role_required()
def update_trail(trail_id):
    trail, err = _get_own_trail(trail_id)
    if err:
        return err
    errors, data = validate_trail(request.get_json(silent=True))
    if errors:
        return jsonify(message="Neispravni podaci.", errors=errors), 400

    _apply(trail, data)
    db.session.commit()
    return jsonify(trail=trail.to_dict()), 200


@trails_bp.delete("/<int:trail_id>")
@role_required()
def delete_trail(trail_id):
    trail, err = _get_own_trail(trail_id)
    if err:
        return err
    images = [trail.image_url] + comment_image_urls(TrailComment.trail_id == trail.id)
    db.session.delete(trail)
    db.session.commit()
    for url in images:
        delete_image(url)
    return "", 204


@trails_bp.post("/<int:trail_id>/image")
@role_required()
def upload_trail_image(trail_id):
    trail, err = _get_own_trail(trail_id)
    if err:
        return err
    try:
        url = save_image(request.files.get("image"), "trails")
    except UploadError as e:
        return jsonify(message=str(e)), 400

    old = trail.image_url
    trail.image_url = url
    db.session.commit()
    delete_image(old)
    return jsonify(trail=trail.to_dict()), 200


@trails_bp.delete("/<int:trail_id>/image")
@role_required()
def delete_trail_image(trail_id):
    trail, err = _get_own_trail(trail_id)
    if err:
        return err
    old = trail.image_url
    trail.image_url = None
    db.session.commit()
    delete_image(old)
    return jsonify(trail=trail.to_dict()), 200
