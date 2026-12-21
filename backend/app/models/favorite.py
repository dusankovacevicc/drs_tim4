from datetime import datetime, timezone

from ..extensions import db


def _utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class FavoriteTrail(db.Model):
    """Staza u listi omiljenih nekog korisnika (jedan red po paru korisnik-staza)."""

    __tablename__ = "favorite_trails"
    __table_args__ = (db.UniqueConstraint("user_id", "trail_id", name="uq_favorite_trails_user_trail"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    trail_id = db.Column(db.Integer, db.ForeignKey("trails.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=_utc_now)

    # Brisanje staze ili korisnika brise i ove redove
    trail = db.relationship("Trail", backref=db.backref("favorited_by", cascade="all, delete-orphan"))
    user = db.relationship("User", backref=db.backref("favorite_trails", cascade="all, delete-orphan"))
