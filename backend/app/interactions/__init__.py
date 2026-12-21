"""Interakcije korisnika sa stazom: ocene i omiljene staze (kasnije i komentari)."""
from flask import Blueprint

interactions_bp = Blueprint("interactions", __name__)

from . import favorites, ratings  # noqa: E402,F401
