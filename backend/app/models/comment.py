from ..extensions import db
from .user import _iso_utc, _utcnow


class TrailComment(db.Model):
    """Komentar na stazu: naslov, tekst i opciona slika."""

    __tablename__ = "trail_comments"

    id = db.Column(db.Integer, primary_key=True)
    trail_id = db.Column(db.Integer, db.ForeignKey("trails.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False)
    text = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    # Brisanje staze ili korisnika brise i komentare (slike sa diska brise ruta koja brise)
    trail = db.relationship("Trail", backref=db.backref("comments", cascade="all, delete-orphan"))
    user = db.relationship("User", lazy="joined",
                           backref=db.backref("trail_comments", cascade="all, delete-orphan"))

    def to_dict(self):
        return {
            "id": self.id,
            "trailId": self.trail_id,
            "title": self.title,
            "text": self.text,
            "imageUrl": self.image_url,
            "createdAt": _iso_utc(self.created_at),
            "author": self.user.to_public_dict(),
        }


def comment_image_urls(*criteria):
    """Slike komentara koji odgovaraju uslovu, da se posle brisanja iz baze sklone i sa diska."""
    query = db.session.query(TrailComment.image_url).filter(TrailComment.image_url.isnot(None), *criteria)
    return [url for (url,) in query]
