from flask import Blueprint

trails_bp = Blueprint("trails", __name__)

from . import routes  # noqa: E402,F401
