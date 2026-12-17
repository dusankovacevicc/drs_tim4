import fakeredis

from app import create_app
from app.config import Config


class TestConfig(Config):
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"  # samo za testove, aplikacija koristi MySQL
    TESTING = True


def test_health():
    app = create_app(TestConfig, redis_override=fakeredis.FakeRedis(decode_responses=True))
    assert app.test_client().get("/api/health").json == {"status": "ok"}
