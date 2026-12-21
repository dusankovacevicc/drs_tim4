// Ista pravila kao na serveru (backend/app/trails/validators.py)
const TEXT = { name: [3, 150], mountain: [2, 80], equipment: [2, 2000] };
const NUMBERS = {
  lengthKm: [false, 0.1, 500],
  elevationGainM: [true, 0, 9000],
  highestPointM: [true, 0, 8849],
  peakLatitude: [false, -90, 90],
  peakLongitude: [false, -180, 180],
  groupSizeMin: [true, 1, 100],
  groupSizeMax: [true, 1, 100],
};
const SELECTS = ["trailType", "season", "departureTime", "difficulty"];
export const MAX_STEPS = 30;
const MAX_STEP_LEN = 1000;

export function toNumber(value) {
  const text = String(value ?? "").trim().replace(",", ".");
  return text === "" ? NaN : Number(text);
}

export function validateTrail(form) {
  const errors = {};

  for (const [field, [min, max]] of Object.entries(TEXT)) {
    const value = String(form[field] ?? "").trim();
    if (!value) errors[field] = "Polje je obavezno.";
    else if (value.length < min) errors[field] = `Najmanje ${min} karaktera.`;
    else if (value.length > max) errors[field] = `Najviše ${max} karaktera.`;
  }

  for (const field of SELECTS) {
    if (!form[field]) errors[field] = "Izaberite vrednost.";
  }

  for (const [field, [integer, low, high]] of Object.entries(NUMBERS)) {
    if (String(form[field] ?? "").trim() === "") { errors[field] = "Polje je obavezno."; continue; }
    const n = toNumber(form[field]);
    if (Number.isNaN(n)) errors[field] = "Unesite broj.";
    else if (integer && !Number.isInteger(n)) errors[field] = "Unesite ceo broj.";
    else if (n < low || n > high) errors[field] = `Vrednost mora biti između ${low} i ${high}.`;
  }

  if (!errors.groupSizeMin && !errors.groupSizeMax && toNumber(form.groupSizeMin) > toNumber(form.groupSizeMax)) {
    errors.groupSizeMax = "Najveća grupa ne može biti manja od najmanje.";
  }

  const hours = form.durationHours === "" ? 0 : toNumber(form.durationHours);
  const mins = form.durationMins === "" ? 0 : toNumber(form.durationMins);
  if (!Number.isInteger(hours) || !Number.isInteger(mins) || hours < 0 || mins < 0 || mins > 59) {
    errors.duration = "Unesite cele sate i minute (0–59).";
  } else if (hours * 60 + mins < 1 || hours * 60 + mins > 7 * 24 * 60) {
    errors.duration = "Trajanje mora biti između 1 minuta i 7 dana.";
  }

  const steps = form.steps.map((s) => s.trim());
  if (!steps.length) errors.steps = "Dodajte bar jednu deonicu rute.";
  else if (steps.length > MAX_STEPS) errors.steps = `Najviše ${MAX_STEPS} deonica.`;
  else if (steps.some((s) => !s)) errors.steps = "Deonica ne može biti prazna.";
  else if (steps.some((s) => s.length > MAX_STEP_LEN)) errors.steps = `Deonica može imati najviše ${MAX_STEP_LEN} karaktera.`;

  return errors;
}
