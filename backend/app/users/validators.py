from datetime import date

from ..auth.validators import EMAIL_RE, password_error  
from ..models import Gender

PROFILE_FIELDS = ["firstName", "lastName", "email", "birthDate", "gender",
                  "country", "street", "streetNumber"]
MAX_LEN = {"firstName": 50, "lastName": 50, "email": 120, "country": 60,
           "street": 100, "streetNumber": 10}


def validate_profile(data):
    """Izmena profila: sva polja kao pri registraciji, lozinka je opciona.

    Vraca (errors, cleaned). Za promenu lozinke salju se currentPassword i newPassword.
    """
    data = data if isinstance(data, dict) else {}
    raw = {f: "" if data.get(f) is None else str(data[f]).strip() for f in PROFILE_FIELDS}
    errors = {}

    for field in PROFILE_FIELDS:
        if not raw[field]:
            errors[field] = "Polje je obavezno."
        elif len(raw[field]) > MAX_LEN.get(field, 10_000):
            errors[field] = f"Najvise {MAX_LEN[field]} karaktera."

    email = raw["email"].lower()
    if "email" not in errors and not EMAIL_RE.match(email):
        errors["email"] = "Neispravan format imejla."

    birth = None
    if "birthDate" not in errors:
        try:
            birth = date.fromisoformat(raw["birthDate"])
            if birth >= date.today():
                errors["birthDate"] = "Datum rodjenja mora biti u proslosti."
            elif birth.year < 1900:
                errors["birthDate"] = "Neispravan datum rodjenja."
        except ValueError:
            errors["birthDate"] = "Datum mora biti u formatu YYYY-MM-DD."

    gender = raw["gender"].upper()
    if "gender" not in errors and gender not in Gender.__members__:
        errors["gender"] = "Pol mora biti MUSKI, ZENSKI ili DRUGO."

    new_password = "" if data.get("newPassword") is None else str(data["newPassword"])
    current_password = "" if data.get("currentPassword") is None else str(data["currentPassword"])
    if new_password:
        err = password_error(new_password)
        if err:
            errors["newPassword"] = err
        if not current_password:
            errors["currentPassword"] = "Unesite trenutnu lozinku."

    if errors:
        return errors, None

    return {}, {
        "first_name": raw["firstName"],
        "last_name": raw["lastName"],
        "email": email,
        "birth_date": birth,
        "gender": Gender[gender],
        "country": raw["country"],
        "street": raw["street"],
        "street_number": raw["streetNumber"],
        "new_password": new_password or None,
        "current_password": current_password or None,
    }


def validate_role_request(data):
    data = data if isinstance(data, dict) else {}
    message = "" if data.get("message") is None else str(data["message"]).strip()
    if len(message) > 500:
        return {"message": "Najvise 500 karaktera."}, None
    return {}, message or None
