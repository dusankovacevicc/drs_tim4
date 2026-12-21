import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { registerUser } from "../api/auth";
import { GENDERS, validateRegister } from "../utils/validation";

const EMPTY = {
  firstName: "", lastName: "", email: "", password: "", confirmPassword: "",
  birthDate: "", gender: "", country: "", street: "", streetNumber: "",
};

const TODAY = new Date().toISOString().slice(0, 10);

function Field({ label, name, type = "text", form, errors, onChange, ...rest }) {
  return (
    <label>
      {label}
      <input name={name} type={type} value={form[name]} onChange={onChange} {...rest} />
      {errors[name] && <span className="error">{errors[name]}</span>}
    </label>
  );
}

export default function Register() {
  const navigate = useNavigate();
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const onChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });
  const p = { form, errors, onChange };

  const onSubmit = async (e) => {
    e.preventDefault();
    setServerError("");
    const errs = validateRegister(form);
    setErrors(errs);
    if (Object.keys(errs).length) return;

    setSubmitting(true);
    try {
      const payload = { ...form, email: form.email.trim() };
      delete payload.confirmPassword; // potvrda lozinke ne ide na server
      await registerUser(payload);
      navigate("/login", { state: { registered: true } });
    } catch (err) {
      const d = err.response?.data;
      if (d?.errors) setErrors(d.errors); // greske sa servera po poljima
      setServerError(d?.message || "Server nije dostupan. Pokušajte ponovo.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page auth-wide">
      <h1>Registracija</h1>
      <form onSubmit={onSubmit} noValidate>
        <div className="form-row">
          <Field label="Ime" name="firstName" autoComplete="given-name" {...p} />
          <Field label="Prezime" name="lastName" autoComplete="family-name" {...p} />
        </div>
        <Field label="Imejl" name="email" type="email" autoComplete="email" {...p} />
        <div className="form-row">
          <Field label="Lozinka" name="password" type="password" autoComplete="new-password" {...p} />
          <Field label="Potvrda lozinke" name="confirmPassword" type="password" autoComplete="new-password" {...p} />
        </div>
        <div className="form-row">
          <Field label="Datum rođenja" name="birthDate" type="date" max={TODAY} {...p} />
          <label>
            Pol
            <select name="gender" value={form.gender} onChange={onChange}>
              <option value="">-- izaberite --</option>
              {GENDERS.map((g) => <option key={g.value} value={g.value}>{g.label}</option>)}
            </select>
            {errors.gender && <span className="error">{errors.gender}</span>}
          </label>
        </div>
        <Field label="Država" name="country" autoComplete="country-name" {...p} />
        <div className="form-row form-row-street">
          <Field label="Ulica" name="street" autoComplete="address-line1" {...p} />
          <Field label="Broj" name="streetNumber" {...p} />
        </div>
        {serverError && <p className="error">{serverError}</p>}
        <button type="submit" disabled={submitting}>{submitting ? "Slanje..." : "Registruj se"}</button>
      </form>
      <p className="muted">Već imate nalog? <Link to="/login">Prijavite se</Link></p>
    </div>
  );
}
