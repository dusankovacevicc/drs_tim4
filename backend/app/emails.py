"""Slanje imejlova preko reda u Redis-u.

Engine samo stavi poruku u red (traje oko 1 ms), a salje je zaseban proces, worker.py.
Tako HTTP zahtev ne ceka SMTP server, kome zna da treba i nekoliko sekundi.

    from app.emails import send_email
    send_email(user.email, "Zahtev odobren", "Postali ste autor.")
"""
import json

import click
import redis
from flask import current_app

from .extensions import redis_client

QUEUE_KEY = "email:queue"    # poruke koje cekaju slanje
FAILED_KEY = "email:failed"  # poruke koje ni posle MAX_ATTEMPTS pokusaja nisu poslate
MAX_ATTEMPTS = 3


def _one_line(value):
    """Novi red u adresi ili naslovu bi pokvario zaglavlje imejla, pa ga menja razmakom."""
    return " ".join(str(value).split())


def send_email(to, subject, body):
    """Stavi imejl u red. Vraca False ako Redis ne radi; akcija koja ga salje ipak uspeva."""
    message = {
        "to": _one_line(to),
        "subject": _one_line(subject),
        "body": "" if body is None else str(body),
        "attempts": 0,
    }
    try:
        redis_client.lpush(QUEUE_KEY, json.dumps(message))
        return True
    except redis.RedisError:
        current_app.logger.exception("Imejl za %s nije stavljen u red", message["to"])
        return False


def register_commands(app):
    @app.cli.command("test-email")
    @click.argument("to")
    def test_email(to):
        """Stavi probni imejl u red: flask test-email ana@primer.rs"""
        send_email(to, "Probni imejl", "Ako ovo citas, email worker radi.")
        click.echo(f"Imejl za {to} je u redu, salje ga worker.py.")
