"""Validacija podataka staze (ista pravila su i na frontendu: src/utils/trailValidation.js)."""
from ..models import DepartureTime, Difficulty, Season, TrailType

TEXT_FIELDS = {"name": (3, 150), "mountain": (2, 80), "equipment": (2, 2000)}
ENUM_FIELDS = {"trailType": TrailType, "season": Season, "departureTime": DepartureTime,
               "difficulty": Difficulty}
# polje -> (tip, min, max)
NUMBER_FIELDS = {
    "lengthKm": (float, 0.1, 500),
    "elevationGainM": (int, 0, 9000),
    "highestPointM": (int, 0, 8849),
    "peakLatitude": (float, -90, 90),
    "peakLongitude": (float, -180, 180),
    "durationMinutes": (int, 1, 7 * 24 * 60),
    "groupSizeMin": (int, 1, 100),
    "groupSizeMax": (int, 1, 100),
}
FLAG_FIELDS = {"isMarked": "is_marked", "hasWaterSource": "has_water_source",
               "hasMountainHut": "has_mountain_hut", "kidFriendly": "kid_friendly",
               "petsAllowed": "pets_allowed"}
COLUMN = {"name": "name", "mountain": "mountain", "equipment": "equipment",
          "trailType": "trail_type", "season": "season", "departureTime": "departure_time",
          "difficulty": "difficulty", "lengthKm": "length_km", "elevationGainM": "elevation_gain_m",
          "highestPointM": "highest_point_m", "peakLatitude": "peak_latitude",
          "peakLongitude": "peak_longitude", "durationMinutes": "duration_minutes",
          "groupSizeMin": "group_size_min", "groupSizeMax": "group_size_max"}
MAX_STEPS = 30
MAX_STEP_LEN = 1000


def _number(value, kind):
    if isinstance(value, bool):  # True/False nisu brojevi
        raise ValueError
    if isinstance(value, str):
        value = value.strip().replace(",", ".")
    number = float(value)
    if number != number or number in (float("inf"), float("-inf")):
        raise ValueError
    if kind is int:
        if number != int(number):
            raise ValueError
        return int(number)
    return number


def validate_trail(data):
    """Vraca (errors, cleaned). errors: polje -> poruka; cleaned: kolona -> vrednost + "steps"."""
    data = data if isinstance(data, dict) else {}
    errors, cleaned = {}, {}

    for field, (min_len, max_len) in TEXT_FIELDS.items():
        value = "" if data.get(field) is None else str(data[field]).strip()
        if field != "equipment":
            value = " ".join(value.split())  # "Stara   planina" -> "Stara planina"
        if not value:
            errors[field] = "Polje je obavezno."
        elif len(value) < min_len:
            errors[field] = f"Najmanje {min_len} karaktera."
        elif len(value) > max_len:
            errors[field] = f"Najvise {max_len} karaktera."
        else:
            cleaned[COLUMN[field]] = value

    for field, enum_cls in ENUM_FIELDS.items():
        value = "" if data.get(field) is None else str(data[field]).strip().upper()
        if not value:
            errors[field] = "Polje je obavezno."
        elif value not in enum_cls.__members__:
            errors[field] = "Neispravna vrednost."
        else:
            cleaned[COLUMN[field]] = enum_cls[value]

    for field, (kind, low, high) in NUMBER_FIELDS.items():
        value = data.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            errors[field] = "Polje je obavezno."
            continue
        try:
            number = _number(value, kind)
        except (TypeError, ValueError):
            errors[field] = "Unesite ceo broj." if kind is int else "Unesite broj."
            continue
        if not low <= number <= high:
            errors[field] = f"Vrednost mora biti izmedju {low} i {high}."
        else:
            cleaned[COLUMN[field]] = round(number, 6) if kind is float else number

    if "group_size_min" in cleaned and "group_size_max" in cleaned \
            and cleaned["group_size_min"] > cleaned["group_size_max"]:
        errors["groupSizeMax"] = "Najveca grupa ne moze biti manja od najmanje."

    for field, column in FLAG_FIELDS.items():
        value = data.get(field, False)
        if not isinstance(value, bool):
            errors[field] = "Vrednost mora biti true ili false."
        else:
            cleaned[column] = value

    steps = data.get("steps")
    if not isinstance(steps, list) or not steps:
        errors["steps"] = "Dodajte bar jednu deonicu rute."
    elif len(steps) > MAX_STEPS:
        errors["steps"] = f"Najvise {MAX_STEPS} deonica."
    else:
        texts = ["" if s is None else str(s).strip() for s in steps]
        if any(not t for t in texts):
            errors["steps"] = "Deonica ne moze biti prazna."
        elif any(len(t) > MAX_STEP_LEN for t in texts):
            errors["steps"] = f"Deonica moze imati najvise {MAX_STEP_LEN} karaktera."
        else:
            cleaned["steps"] = texts

    if errors:
        return errors, None
    return {}, cleaned
