import redis
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_socketio import SocketIO
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
socketio = SocketIO()  # WebSocket za real-time dogadjaje (vidi app/realtime)


class RedisClient:
    """Drzi jednu Redis konekciju; init_app se poziva u create_app."""

    def __init__(self):
        self.client = None

    def init_app(self, app, client=None):
        self.client = client or redis.Redis.from_url(app.config["REDIS_URL"], decode_responses=True)

    def __getattr__(self, name):
        return getattr(self.client, name)


redis_client = RedisClient()
