from flask import Flask, jsonify
from flask_cors import CORS

from .config import Config
from .extensions import db, jwt, migrate, redis_client


def create_app(config_class=Config, redis_override=None):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    redis_client.init_app(app, redis_override)
    CORS(app, origins=[app.config["CLIENT_URL"]])

    from .auth import auth_bp
    app.register_blueprint(auth_bp, url_prefix="/api/auth")

    from .auth import jwt_callbacks  # noqa: F401

    @app.get("/api/health")
    def health():
        return jsonify(status="ok")

    # Flask-Migrate poredi ove modele sa bazom; tabele pravi "flask db upgrade"
    from . import models  # noqa: F401

    return app
