import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Lokalno: 127.0.0.1 i debug. U Docker-u HOST i DEBUG postavlja Dockerfile.
    app.run(
        host=os.getenv("HOST", "127.0.0.1"),
        port=5000,
        debug=os.getenv("DEBUG", "1") == "1",
    )
