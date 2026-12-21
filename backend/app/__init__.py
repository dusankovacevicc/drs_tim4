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

    from .users import users_bp
    app.register_blueprint(users_bp, url_prefix="/api/users")

    from .admin import admin_bp
    app.register_blueprint(admin_bp, url_prefix="/api/admin")

    from .trails import trails_bp
    app.register_blueprint(trails_bp, url_prefix="/api/trails")

    from .interactions import interactions_bp  # ocene (i kasnije omiljene, komentari)
    app.register_blueprint(interactions_bp, url_prefix="/api/trails")

    from .uploads import uploads_bp
    app.register_blueprint(uploads_bp, url_prefix="/api/uploads")

    from .auth import jwt_callbacks  # noqa: F401

    from .emails import register_commands
    register_commands(app)

    @app.errorhandler(413)
    def too_large(_e):
        mb = app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024)
        return jsonify(message=f"Fajl je prevelik (najvise {mb} MB)."), 413

    @app.get("/api/health")
    def health():
        return jsonify(status="ok")

    # Flask-Migrate poredi ove modele sa bazom; tabele pravi "flask db upgrade"
    from . import models  # noqa: F401

    return app
