"""WebSocket (Flask-SocketIO), zajednicki za ceo tim.

Klijent se povezuje sa JWT tokenom: io(URL, { auth: { token } }).
Pri povezivanju korisnik ulazi u sobe:
  user:<id>  - licna obavestenja (odluka o zahtevu, pracene staze, nevreme...)
  admins     - svi administratori (novi zahtevi za autora)

Slanje iz koda:
  from app.realtime import emit_to_user, emit_to_admins
  emit_to_user(user.id, "trail:new_ascent", {...})

Iz zasebnog procesa (worker) koji nema Flask app:
  from flask_socketio import SocketIO
  SocketIO(message_queue=REDIS_URL).emit("dogadjaj", data, to="user:5")
"""
from flask_jwt_extended import decode_token
from flask_socketio import ConnectionRefusedError, join_room

from ..auth.service import is_blacklisted
from ..extensions import db, socketio
from ..models import Role, User

ADMINS_ROOM = "admins"


def user_room(user_id):
    return f"user:{user_id}"


def emit_to_user(user_id, event, data):
    socketio.emit(event, data, to=user_room(user_id))


def emit_to_admins(event, data):
    socketio.emit(event, data, to=ADMINS_ROOM)


@socketio.on("connect")
def on_connect(auth):
    token = auth.get("token") if isinstance(auth, dict) else None
    if not token:
        raise ConnectionRefusedError("Potrebna je prijava.")
    try:
        claims = decode_token(token)
    except Exception:
        raise ConnectionRefusedError("Neispravan ili istekao token.")
    if claims.get("type") != "access" or is_blacklisted(claims["jti"]):
        raise ConnectionRefusedError("Sesija vise ne vazi. Prijavite se ponovo.")

    user = db.session.get(User, int(claims["sub"]))
    if not user:
        raise ConnectionRefusedError("Korisnik ne postoji.")

    join_room(user_room(user.id))
    if user.role == Role.ADMIN:
        join_room(ADMINS_ROOM)
