"""Interakcije korisnika sa stazom: ocene (kasnije i omiljene staze i komentari)."""
from flask import Blueprint

interactions_bp = Blueprint("interactions", __name__)

from . import ratings  # noqa: E402,F401
