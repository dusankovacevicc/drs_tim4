import os

from app import create_app
from app.extensions import socketio

app = create_app()

if __name__ == "__main__":
    # Lokalno: 127.0.0.1 i debug. U Docker-u HOST i DEBUG postavlja Dockerfile.
    # socketio.run umesto app.run, da bi radio i WebSocket
    socketio.run(
        app,
        host=os.getenv("HOST", "127.0.0.1"),
        port=5000,
        debug=os.getenv("DEBUG", "1") == "1",
        allow_unsafe_werkzeug=True,
    )
