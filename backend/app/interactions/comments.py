from flask import g, jsonify, request

from ..auth.decorators import role_required
from ..emails import send_email
from ..extensions import db
from ..models import Role, Trail, TrailComment
from ..uploads import UploadError, delete_image, save_image
from . import interactions_bp

TITLE_MAX = 100
TEXT_MAX = 2000
DEFAULT_PER_PAGE = 10
MAX_PER_PAGE = 50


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


def _text(data, name):
    value = data.get(name)
    # browser pri slanju forme svaki novi red salje kao \r\n; brojimo ga kao jedan znak
    return "" if value is None else str(value).replace("\r\n", "\n").replace("\r", "\n").strip()


def validate_comment(data):
    """Vraca (title, text, errors)."""
    title, text = _text(data, "title"), _text(data, "text")
    errors = {}
    if not title:
        errors["title"] = "Unesite naslov."
    elif len(title) > TITLE_MAX:
        errors["title"] = f"Naslov moze imati najvise {TITLE_MAX} karaktera."
    if not text:
        errors["text"] = "Unesite tekst komentara."
    elif len(text) > TEXT_MAX:
        errors["text"] = f"Tekst moze imati najvise {TEXT_MAX} karaktera."
    return title, text, errors


def _notify_author(trail, comment):
    """Imejl autoru staze: ko je komentarisao, na koju stazu i tekst komentara."""
    author, commenter = trail.author, comment.user
    if author.id == commenter.id:  # sopstveni komentar ne javljamo
        return
    send_email(
        author.email,
        f"Novi komentar na stazu {trail.name}",
        f"Zdravo {author.first_name},\n\n"
        f"{commenter.first_name} {commenter.last_name} je ostavio/la komentar na vasu stazu \"{trail.name}\".\n\n"
        f"{comment.title}\n{comment.text}\n",
    )


@interactions_bp.get("/<int:trail_id>/comments")
def list_comments(trail_id):
    """Javno: komentari na stazu, najnoviji prvi.

    Za "Ucitaj jos" frontend salje before=<id poslednjeg prikazanog>, pa dobija samo starije od njega.
    Tako brisanje ili novi komentar u medjuvremenu ne preskacu i ne ponavljaju komentare,
    sto bi se desilo sa page=2. Strane (page) i dalje rade.
    """
    _, err = _trail_or_404(trail_id)
    if err:
        return err
    page = max(_int_arg("page", 1), 1)
    per_page = min(max(_int_arg("perPage", DEFAULT_PER_PAGE), 1), MAX_PER_PAGE)
    query = TrailComment.query.filter_by(trail_id=trail_id)
    total = query.count()
    before = _int_arg("before", None)
    if before:
        query = query.filter(TrailComment.id < before)
        page = 1
    # id raste redom upisa, pa je "najnoviji prvi" isto sto i id opadajuce
    result = query.order_by(TrailComment.id.desc()).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify(
        comments=[c.to_dict() for c in result.items],
        total=total,
        page=result.page,
        pages=result.pages,
        hasMore=result.has_next,
    ), 200


@interactions_bp.post("/<int:trail_id>/comments")
@role_required()
def add_comment(trail_id):
    """Novi komentar. multipart/form-data (title, text, image opciono) ili JSON (title, text)."""
    trail, err = _trail_or_404(trail_id)
    if err:
        return err
    if request.mimetype == "multipart/form-data":
        data = request.form
    else:
        data = request.get_json(silent=True)
        data = data if isinstance(data, dict) else {}
    title, text, errors = validate_comment(data)
    if errors:
        return jsonify(message="Neispravni podaci.", errors=errors), 400

    image_url = None
    if request.files.get("image"):
        try:
            image_url = save_image(request.files["image"], "comments")
        except UploadError as e:
            return jsonify(message="Neispravni podaci.", errors={"image": str(e)}), 400

    comment = TrailComment(trail_id=trail.id, user_id=g.current_user.id, title=title, text=text,
                           image_url=image_url)
    db.session.add(comment)
    db.session.commit()
    _notify_author(trail, comment)
    return jsonify(comment=comment.to_dict()), 201


@interactions_bp.delete("/<int:trail_id>/comments/<int:comment_id>")
@role_required()
def delete_comment(trail_id, comment_id):
    """Brise svoj komentar; admin moze bilo koji."""
    comment = TrailComment.query.filter_by(id=comment_id, trail_id=trail_id).first()
    if not comment:
        return jsonify(message="Komentar ne postoji."), 404
    user = g.current_user
    if comment.user_id != user.id and user.role != Role.ADMIN:
        return jsonify(message="Mozete obrisati samo svoj komentar."), 403
    image_url = comment.image_url
    db.session.delete(comment)
    db.session.commit()
    delete_image(image_url)
    return "", 204
