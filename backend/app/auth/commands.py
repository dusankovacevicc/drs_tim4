from datetime import date

import click

from ..extensions import db
from ..models import Gender, Role, User
from . import auth_bp
from .validators import EMAIL_RE, password_error


@auth_bp.cli.command("create-admin")
@click.option("--email", prompt="Imejl")
@click.option("--password", prompt="Lozinka", hide_input=True, confirmation_prompt=True)
@click.option("--first-name", default="Admin", show_default=True)
@click.option("--last-name", default="Admin", show_default=True)
def create_admin(email, password, first_name, last_name):
    """Napravi admin nalog, ili postojeci nalog sa tim imejlom unapredi u admina."""
    email = email.strip().lower()
    if not EMAIL_RE.match(email) or len(email) > 120:
        raise click.ClickException("Neispravan imejl.")

    user = User.query.filter_by(email=email).first()
    if user:
        user.role = Role.ADMIN
        click.echo(f"Postojeci korisnik {email} je sada ADMIN. Lozinka nije promenjena.")
    else:
        err = password_error(password)
        if err:
            raise click.ClickException(err)
        first_name, last_name = first_name.strip(), last_name.strip()
        if not (0 < len(first_name) <= 50 and 0 < len(last_name) <= 50):
            raise click.ClickException("Ime i prezime: od 1 do 50 karaktera.")
        user = User(
            first_name=first_name, last_name=last_name, email=email,
            birth_date=date(2000, 1, 1), gender=Gender.DRUGO,
            country="Srbija", street="-", street_number="-", role=Role.ADMIN,
        )
        user.set_password(password)
        db.session.add(user)
        click.echo(f"Napravljen admin {email}.")
    db.session.commit()