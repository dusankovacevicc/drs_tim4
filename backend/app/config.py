import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()


class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "mysql+pymysql://root:root@localhost:3306/drs")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-secret-promeni")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=int(os.getenv("JWT_ACCESS_MINUTES", "60")))

    CLIENT_URL = os.getenv("CLIENT_URL", "http://localhost:5173")

    LOGIN_MAX_ATTEMPTS = int(os.getenv("LOGIN_MAX_ATTEMPTS", "3"))
    LOGIN_BLOCK_SECONDS = int(os.getenv("LOGIN_BLOCK_SECONDS", "900"))

    # Slike (profilne, staze...) se cuvaju na disku i serviraju preko /api/uploads/...
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads"))
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_MB", "5")) * 1024 * 1024

    # Preko Redis-a i drugi procesi (worker-i) mogu da salju WebSocket dogadjaje.
    # Prazno = bez reda poruka (radi samo unutar jednog procesa, npr. testovi).
    SOCKETIO_MESSAGE_QUEUE = os.getenv("SOCKETIO_MESSAGE_QUEUE", REDIS_URL) or None

    # Imejl: Engine stavlja poruke u red u Redis-u, a salje ih worker.py preko SMTP-a
    SMTP_HOST = os.getenv("SMTP_HOST", "")  # prazno = worker samo ispise imejl u log
    SMTP_PORT = int(os.getenv("SMTP_PORT", "1025"))
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    SMTP_TLS = os.getenv("SMTP_TLS", "0") == "1"
    SMTP_FROM = os.getenv("SMTP_FROM", "Planinarske staze <noreply@staze.local>")
