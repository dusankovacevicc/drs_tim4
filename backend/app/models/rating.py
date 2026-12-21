from datetime import datetime, timezone

from ..extensions import db


def _utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class TrailRating(db.Model):
    """Ocena staze od 1 do 5. Korisnik ima najvise jednu ocenu po stazi i moze da je promeni."""

    __tablename__ = "trail_ratings"
    __table_args__ = (
        # jedan red po paru (staza, korisnik); baza odbija drugu ocenu istog korisnika
        db.UniqueConstraint("trail_id", "user_id", name="uq_trail_ratings_trail_user"),
        db.CheckConstraint("value BETWEEN 1 AND 5", name="ck_trail_ratings_value"),
    )

    id = db.Column(db.Integer, primary_key=True)
    trail_id = db.Column(db.Integer, db.ForeignKey("trails.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    value = db.Column(db.SmallInteger, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=_utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=_utc_now, onupdate=_utc_now)

    # Brisanje staze ili korisnika brise i njihove ocene
    trail = db.relationship("Trail", backref=db.backref("ratings", cascade="all, delete-orphan"))
    user = db.relationship("User", backref=db.backref("trail_ratings", cascade="all, delete-orphan"))
