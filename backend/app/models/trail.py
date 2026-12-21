import enum
from datetime import datetime, timezone

from ..extensions import db


def _utc_now():
    """Trenutno UTC vreme, bez zone (kolone su DateTime bez zone; datetime.utcnow je zastareo)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _iso_utc(value):
    """"2026-12-21T11:20:45Z": sa "Z" browser zna da je UTC i prikaze lokalno vreme."""
    return value.isoformat(timespec="seconds") + "Z"


class TrailType(str, enum.Enum):
    KRUZNA = "KRUZNA"
    JEDNOSMERNA = "JEDNOSMERNA"
    USPON_NA_VRH = "USPON_NA_VRH"
    GREBENSKA = "GREBENSKA"
    UZ_REKU = "UZ_REKU"


class Difficulty(str, enum.Enum):
    LAKA = "LAKA"
    SREDNJA = "SREDNJA"
    ZAHTEVNA = "ZAHTEVNA"


class Season(str, enum.Enum):
    PROLECE = "PROLECE"
    LETO = "LETO"
    JESEN = "JESEN"
    ZIMA = "ZIMA"
    CELA_GODINA = "CELA_GODINA"


class DepartureTime(str, enum.Enum):
    """Preporuceno doba dana za polazak."""
    RANO_JUTRO = "RANO_JUTRO"
    JUTRO = "JUTRO"
    PREPODNE = "PREPODNE"
    POPODNE = "POPODNE"


class Trail(db.Model):
    __tablename__ = "trails"

    id = db.Column(db.Integer, primary_key=True)
    # Brisanje korisnika brise i njegove staze (u bazi, ON DELETE CASCADE)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    name = db.Column(db.String(150), nullable=False)
    mountain = db.Column(db.String(80), nullable=False, index=True)  # planinski masiv
    trail_type = db.Column(db.Enum(TrailType), nullable=False)
    length_km = db.Column(db.Float, nullable=False)
    elevation_gain_m = db.Column(db.Integer, nullable=False)  # ukupan uspon
    highest_point_m = db.Column(db.Integer, nullable=False)   # nadmorska visina najvise tacke
    # Koordinate najvise tacke; trebaju za vremensku prognozu
    peak_latitude = db.Column(db.Float, nullable=False)
    peak_longitude = db.Column(db.Float, nullable=False)
    season = db.Column(db.Enum(Season), nullable=False)
    departure_time = db.Column(db.Enum(DepartureTime), nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)  # procenjeno trajanje
    difficulty = db.Column(db.Enum(Difficulty), nullable=False)
    group_size_min = db.Column(db.Integer, nullable=False)
    group_size_max = db.Column(db.Integer, nullable=False)
    equipment = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(500))

    # Dodatne oznake
    is_marked = db.Column(db.Boolean, nullable=False, default=False)
    has_water_source = db.Column(db.Boolean, nullable=False, default=False)
    has_mountain_hut = db.Column(db.Boolean, nullable=False, default=False)
    kid_friendly = db.Column(db.Boolean, nullable=False, default=False)
    pets_allowed = db.Column(db.Boolean, nullable=False, default=False)

    created_at = db.Column(db.DateTime, nullable=False, default=_utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=_utc_now, onupdate=_utc_now)

    author = db.relationship("User", lazy="joined")
    # Opis rute po deonicama, redom
    steps = db.relationship("TrailStep", order_by="TrailStep.position", cascade="all, delete-orphan",
                            passive_deletes=True, lazy="selectin")

    def to_summary(self):
        """Kratak prikaz za listu staza."""
        return {
            "id": self.id,
            "name": self.name,
            "mountain": self.mountain,
            "trailType": self.trail_type.value,
            "difficulty": self.difficulty.value,
            "lengthKm": self.length_km,
            "elevationGainM": self.elevation_gain_m,
            "highestPointM": self.highest_point_m,
            "durationMinutes": self.duration_minutes,
            "imageUrl": self.image_url,
            "author": self._author_dict(),
            "createdAt": _iso_utc(self.created_at),
        }

    def to_dict(self):
        """Svi podaci za stranicu staze."""
        return {
            **self.to_summary(),
            "peakLatitude": self.peak_latitude,
            "peakLongitude": self.peak_longitude,
            "season": self.season.value,
            "departureTime": self.departure_time.value,
            "groupSizeMin": self.group_size_min,
            "groupSizeMax": self.group_size_max,
            "equipment": self.equipment,
            "steps": [s.description for s in self.steps],
            "isMarked": self.is_marked,
            "hasWaterSource": self.has_water_source,
            "hasMountainHut": self.has_mountain_hut,
            "kidFriendly": self.kid_friendly,
            "petsAllowed": self.pets_allowed,
            "updatedAt": _iso_utc(self.updated_at),
        }

    def _author_dict(self):
        a = self.author
        return {"id": a.id, "firstName": a.first_name, "lastName": a.last_name,
                "profileImageUrl": a.profile_image_url}


class TrailStep(db.Model):
    """Jedna deonica rute (korak), npr. "Od Babinog zuba do Zekine cuke, 1 h"."""
    __tablename__ = "trail_steps"

    id = db.Column(db.Integer, primary_key=True)
    trail_id = db.Column(db.Integer, db.ForeignKey("trails.id", ondelete="CASCADE"), nullable=False, index=True)
    position = db.Column(db.Integer, nullable=False)  # 1, 2, 3...
    description = db.Column(db.Text, nullable=False)
