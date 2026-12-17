import enum
from datetime import datetime

from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db


class Role(str, enum.Enum):
    PLANINAR = "PLANINAR"
    AUTOR = "AUTOR"
    ADMIN = "ADMIN"


class Gender(str, enum.Enum):
    MUSKI = "MUSKI"
    ZENSKI = "ZENSKI"
    DRUGO = "DRUGO"


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    birth_date = db.Column(db.Date, nullable=False)
    gender = db.Column(db.Enum(Gender), nullable=False)
    country = db.Column(db.String(60), nullable=False)
    street = db.Column(db.String(100), nullable=False)
    street_number = db.Column(db.String(10), nullable=False)
    role = db.Column(db.Enum(Role), nullable=False, default=Role.PLANINAR)
    profile_image_url = db.Column(db.String(500))  # Igor puni kroz upload slike
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "firstName": self.first_name,
            "lastName": self.last_name,
            "email": self.email,
            "birthDate": self.birth_date.isoformat(),
            "gender": self.gender.value,
            "country": self.country,
            "street": self.street,
            "streetNumber": self.street_number,
            "role": self.role.value,
            "profileImageUrl": self.profile_image_url,
            "createdAt": self.created_at.isoformat(),
        }