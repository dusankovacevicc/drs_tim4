import fakeredis
import pytest

from app import create_app
from app.config import Config
from app.extensions import db


class TestConfig(Config):
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"  # samo za testove, aplikacija koristi MySQL
    JWT_SECRET_KEY = "tajna-samo-za-testove-dovoljno-dugacka"
    TESTING = True
    SOCKETIO_MESSAGE_QUEUE = None  # testovi ne koriste pravi Redis


@pytest.fixture
def app(tmp_path):
    """Aplikacija sa praznom bazom u memoriji; svaki test dobija novu."""
    app = create_app(TestConfig, redis_override=fakeredis.FakeRedis(decode_responses=True))
    app.config["UPLOAD_FOLDER"] = str(tmp_path / "uploads")
    with app.app_context():
        db.create_all()  # testovima ne trebaju migracije, samo tabele
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()
