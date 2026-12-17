import fakeredis
from flask_migrate import check, upgrade

from app import create_app

from .conftest import TestConfig


def test_migracije_prate_modele(tmp_path):
    """Pada ako neko promeni model, a zaboravi "flask db migrate"."""

    class MigrationConfig(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'test.db'}"

    app = create_app(MigrationConfig, redis_override=fakeredis.FakeRedis(decode_responses=True))
    with app.app_context():
        upgrade()
        check()  # poredi modele sa tabelama; ako ima razlike, baca gresku
