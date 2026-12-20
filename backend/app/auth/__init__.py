from flask import Blueprint

auth_bp = Blueprint("auth", __name__, cli_group=None)  # komande: flask create-admin

from . import commands, routes  # noqa: E402,F401
