"""Slanje imejlova preko reda u Redis-u.

Engine samo stavi poruku u red (traje oko 1 ms), a salje je zaseban proces, worker.py.
Tako HTTP zahtev ne ceka SMTP server, kome zna da treba i nekoliko sekundi.

    from app.emails import send_email
    send_email(user.email, "Zahtev odobren", "Postali ste autor.")
"""
import json

import click

from .extensions import redis_client

QUEUE_KEY = "email:queue"    # poruke koje cekaju slanje
FAILED_KEY = "email:failed"  # poruke koje ni posle MAX_ATTEMPTS pokusaja nisu poslate
MAX_ATTEMPTS = 3


def send_email(to, subject, body):
    message = {"to": to, "subject": subject, "body": body, "attempts": 0}
    redis_client.lpush(QUEUE_KEY, json.dumps(message))


def register_commands(app):
    @app.cli.command("test-email")
    @click.argument("to")
    def test_email(to):
        """Stavi probni imejl u red: flask test-email ana@primer.rs"""
        send_email(to, "Probni imejl", "Ako ovo citas, email worker radi.")
        click.echo(f"Imejl za {to} je u redu, salje ga worker.py.")
