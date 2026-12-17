import re
from datetime import date

from ..models import Gender

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
REQUIRED = ["firstName", "lastName", "email", "password", "birthDate",
            "gender", "country", "street", "streetNumber"]


def validate_registration(data):
    """Vraca (errors, cleaned). errors je dict: polje -> poruka."""
    errors = {}
    data = data if isinstance(data, dict) else {}
    data = {f: "" if data.get(f) is None else str(data[f]) for f in REQUIRED}

    for field in REQUIRED:
        if not str(data.get(field, "")).strip():
            errors[field] = "Polje je obavezno."

    email = str(data.get("email", "")).strip().lower()
    if email and not EMAIL_RE.match(email):
        errors["email"] = "Neispravan format imejla."

    password = str(data.get("password", ""))
    if password and (len(password) < 8 or not re.search(r"\d", password)
                     or not re.search(r"[A-Za-z]", password)):
        errors["password"] = "Lozinka mora imati bar 8 karaktera, bar jedno slovo i bar jednu cifru."

    birth = None
    if data.get("birthDate"):
        try:
            birth = date.fromisoformat(str(data["birthDate"]))
            if birth >= date.today():
                errors["birthDate"] = "Datum rodjenja mora biti u proslosti."
            elif birth.year < 1900:
                errors["birthDate"] = "Neispravan datum rodjenja."
        except ValueError:
            errors["birthDate"] = "Datum mora biti u formatu YYYY-MM-DD."

    gender = str(data.get("gender", "")).upper()
    if gender and gender not in Gender.__members__:
        errors["gender"] = "Pol mora biti MUSKI, ZENSKI ili DRUGO."

    for field, max_len in [("firstName", 50), ("lastName", 50), ("country", 60),
                           ("street", 100), ("streetNumber", 10)]:
        if len(str(data.get(field, "")).strip()) > max_len:
            errors[field] = f"Najvise {max_len} karaktera."

    for field, max_len in [("email", 120), ("firstName", 50), ("lastName", 50), ("country", 60),
                           ("street", 100), ("streetNumber", 10)]:
        if len(str(data.get(field, "")).strip()) > max_len:
            errors[field] = f"Najvise {max_len} karaktera."

    if errors:
        return errors, None

    cleaned = {
        "first_name": data["firstName"].strip(),
        "last_name": data["lastName"].strip(),
        "email": email,
        "password": password,
        "birth_date": birth,
        "gender": Gender[gender],
        "country": data["country"].strip(),
        "street": data["street"].strip(),
        "street_number": str(data["streetNumber"]).strip(),
    }
    return {}, cleaned