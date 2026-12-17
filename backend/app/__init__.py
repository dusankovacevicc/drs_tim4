from flask import Flask, jsonify
from flask_cors import CORS

from .config import Config
from .extensions import db, jwt, redis_client


def create_app(config_class=Config, redis_override=None):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    jwt.init_app(app)
    redis_client.init_app(app, redis_override)
    CORS(app, origins=[app.config["CLIENT_URL"]])

    # Registracija blueprint-ova, svako dodaje svoj, npr:
    # from .auth import auth_bp
    # app.register_blueprint(auth_bp, url_prefix="/api/auth")

    @app.get("/api/health")
    def health():
        return jsonify(status="ok")

    with app.app_context():
        from . import models  # noqa: F401
        db.create_all()  # privremeno, dok se ne uvede Flask-Migrate

    return app
