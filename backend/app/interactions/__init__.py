"""Interakcije korisnika sa stazom: ocene, omiljene staze i komentari."""
from flask import Blueprint

interactions_bp = Blueprint("interactions", __name__)

from . import comments, favorites, ratings  # noqa: E402,F401
