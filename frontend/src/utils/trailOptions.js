// Vrednosti moraju biti iste kao enum-i u backend/app/models/trail.py
export const TRAIL_TYPES = [
  { value: "KRUZNA", label: "Kružna" },
  { value: "JEDNOSMERNA", label: "Jednosmerna" },
  { value: "USPON_NA_VRH", label: "Uspon na vrh" },
  { value: "GREBENSKA", label: "Grebenska" },
  { value: "UZ_REKU", label: "Staza uz reku" },
];

export const DIFFICULTIES = [
  { value: "LAKA", label: "Laka" },
  { value: "SREDNJA", label: "Srednja" },
  { value: "ZAHTEVNA", label: "Zahtevna" },
];

export const SEASONS = [
  { value: "PROLECE", label: "Proleće" },
  { value: "LETO", label: "Leto" },
  { value: "JESEN", label: "Jesen" },
  { value: "ZIMA", label: "Zima" },
  { value: "CELA_GODINA", label: "Cela godina" },
];

export const DEPARTURE_TIMES = [
  { value: "RANO_JUTRO", label: "Rano jutro (do 7h)" },
  { value: "JUTRO", label: "Jutro (7–9h)" },
  { value: "PREPODNE", label: "Prepodne (9–12h)" },
  { value: "POPODNE", label: "Popodne (posle 12h)" },
];

export const FLAGS = [
  { name: "isMarked", label: "Markirana staza" },
  { name: "hasWaterSource", label: "Izvor vode na stazi" },
  { name: "hasMountainHut", label: "Planinarski dom na stazi" },
  { name: "kidFriendly", label: "Pogodno za decu" },
  { name: "petsAllowed", label: "Dozvoljeni kućni ljubimci" },
];

export function labelOf(options, value) {
  return options.find((o) => o.value === value)?.label ?? value;
}

export function formatDuration(minutes) {
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  if (!h) return `${m} min`;
  return m ? `${h} h ${m} min` : `${h} h`;
}
