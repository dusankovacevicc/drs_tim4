"""Cuvanje slika na disku; koriste ga profil, staze, komentari, dnevnik.

    url = save_image(request.files["image"], "trails")   # npr. /api/uploads/trails/ab12.jpg
    delete_image(stara_url)
"""
import os
import uuid

from flask import Blueprint, current_app, send_from_directory

uploads_bp = Blueprint("uploads", __name__)

URL_PREFIX = "/api/uploads/"

# Potpis prvih bajtova fajla -> ekstenzija (ne verujemo samo imenu fajla)
_SIGNATURES = [
    (b"\xff\xd8\xff", "jpg"),
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"GIF87a", "gif"),
    (b"GIF89a", "gif"),
]


class UploadError(ValueError):
    pass


def _detect_ext(head):
    for sig, ext in _SIGNATURES:
        if head.startswith(sig):
            return ext
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    return None


def save_image(file, subdir):
    if file is None or not file.filename:
        raise UploadError("Izaberite sliku.")
    head = file.stream.read(16)
    file.stream.seek(0)
    ext = _detect_ext(head)
    if not ext:
        raise UploadError("Dozvoljene su samo slike (JPG, PNG, GIF, WEBP).")

    folder = os.path.join(current_app.config["UPLOAD_FOLDER"], subdir)
    os.makedirs(folder, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{ext}"
    file.save(os.path.join(folder, name))
    return f"{URL_PREFIX}{subdir}/{name}"


def delete_image(url):
    """Brise fajl koji je napravio save_image; tudje/spoljne URL-ove ignorise."""
    if not url or not url.startswith(URL_PREFIX):
        return
    root = os.path.realpath(current_app.config["UPLOAD_FOLDER"])
    path = os.path.realpath(os.path.join(root, url[len(URL_PREFIX):]))
    if path.startswith(root + os.sep) and os.path.isfile(path):
        os.remove(path)


@uploads_bp.get("/<path:filename>")
def serve(filename):
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)
