// Ista pravila kao na serveru (backend/app/auth/validators.py i backend/app/users/validators.py)
export const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const MAX_LEN = { firstName: 50, lastName: 50, email: 120, country: 60, street: 100, streetNumber: 10 };

export const GENDERS = [
  { value: "MUSKI", label: "Muški" },
  { value: "ZENSKI", label: "Ženski" },
  { value: "DRUGO", label: "Drugo" },
];

export function passwordError(password) {
  if (password.length < 8 || !/\d/.test(password) || !/[A-Za-z]/.test(password)) {
    return "Lozinka mora imati bar 8 karaktera, bar jedno slovo i bar jednu cifru.";
  }
  return null;
}

export function validateProfile(form) {
  const errors = {};
  for (const field of ["firstName", "lastName", "email", "birthDate", "gender", "country", "street", "streetNumber"]) {
    const value = String(form[field] ?? "").trim();
    if (!value) errors[field] = "Polje je obavezno.";
    else if (MAX_LEN[field] && value.length > MAX_LEN[field]) errors[field] = `Najviše ${MAX_LEN[field]} karaktera.`;
  }
  if (!errors.email && !EMAIL_RE.test(form.email.trim())) errors.email = "Neispravan format imejla.";
  if (!errors.birthDate) {
    const birth = new Date(form.birthDate);
    if (Number.isNaN(birth.getTime()) || birth.getFullYear() < 1900) errors.birthDate = "Neispravan datum rođenja.";
    else if (birth >= new Date(new Date().toDateString())) errors.birthDate = "Datum rođenja mora biti u prošlosti.";
  }
  if (form.newPassword) {
    const err = passwordError(form.newPassword);
    if (err) errors.newPassword = err;
    else if (form.newPassword !== form.confirmPassword) errors.confirmPassword = "Lozinke se ne poklapaju.";
    if (!form.currentPassword) errors.currentPassword = "Unesite trenutnu lozinku.";
  }
  return errors;
}

const IMAGE_TYPES = ["image/jpeg", "image/png", "image/gif", "image/webp"];
export const MAX_IMAGE_MB = 5;

export function imageError(file) {
  if (!file) return "Izaberite sliku.";
  if (!IMAGE_TYPES.includes(file.type)) return "Dozvoljene su samo slike (JPG, PNG, GIF, WEBP).";
  if (file.size > MAX_IMAGE_MB * 1024 * 1024) return `Slika može imati najviše ${MAX_IMAGE_MB} MB.`;
  return null;
}

// Registracija: ista polja kao profil + lozinka i potvrda
export function validateRegister(form) {
  const errors = validateProfile({ ...form, newPassword: "" });
  if (!form.password) errors.password = "Polje je obavezno.";
  else {
    const err = passwordError(form.password);
    if (err) errors.password = err;
  }
  if (!form.confirmPassword) errors.confirmPassword = "Polje je obavezno.";
  else if (form.password && form.password !== form.confirmPassword) errors.confirmPassword = "Lozinke se ne poklapaju.";
  return errors;
}

export function validateLogin(form) {
  const errors = {};
  if (!form.email.trim()) errors.email = "Unesite imejl.";
  else if (!EMAIL_RE.test(form.email.trim())) errors.email = "Neispravan format imejla.";
  if (!form.password) errors.password = "Unesite lozinku.";
  return errors;
}
