import enum

from ..extensions import db
from .user import _iso_utc, _utcnow


class RoleRequestStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class RoleRequest(db.Model):
    """Zahtev planinara da postane autor; o njemu odlucuje administrator."""

    __tablename__ = "role_requests"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    message = db.Column(db.String(500))  # opciona poruka korisnika administratoru
    status = db.Column(db.Enum(RoleRequestStatus), nullable=False, default=RoleRequestStatus.PENDING, index=True)
    rejection_reason = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)
    decided_at = db.Column(db.DateTime)
    decided_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))

    user = db.relationship(
        "User",
        foreign_keys=[user_id],
        backref=db.backref("role_requests", cascade="all, delete-orphan", passive_deletes=True),
    )
    decided_by = db.relationship("User", foreign_keys=[decided_by_id])

    def to_dict(self, with_user=False):
        data = {
            "id": self.id,
            "userId": self.user_id,
            "message": self.message,
            "status": self.status.value,
            "rejectionReason": self.rejection_reason,
            "createdAt": _iso_utc(self.created_at),
            "decidedAt": _iso_utc(self.decided_at) if self.decided_at else None,
        }
        if with_user and self.user:
            data["user"] = {
                "id": self.user.id,
                "firstName": self.user.first_name,
                "lastName": self.user.last_name,
                "email": self.user.email,
                "profileImageUrl": self.user.profile_image_url,
            }
        return data
