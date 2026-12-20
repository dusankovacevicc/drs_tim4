import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { useAuth } from "../context/useAuth";
import { validateLogin } from "../utils/validation";

export default function Login() {
  const { login } = useAuth();
  const location = useLocation();
  const [form, setForm] = useState({ email: "", password: "" });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [blockedUntil, setBlockedUntil] = useState(null);
  const [now, setNow] = useState(() => Date.now());
  const [submitting, setSubmitting] = useState(false);

  const info = location.state?.registered
    ? "Nalog je napravljen. Prijavite se."
    : location.state?.message;

  // Odbrojavanje dok traje blokada
  useEffect(() => {
    if (!blockedUntil) return;
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, [blockedUntil]);

  const secondsLeft = blockedUntil ? Math.max(0, Math.ceil((blockedUntil - now) / 1000)) : 0;
  const blocked = secondsLeft > 0;

  const onChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const onSubmit = async (e) => {
    e.preventDefault();
    setServerError("");
    const errs = validateLogin(form);
    setErrors(errs);
    if (Object.keys(errs).length || blocked) return;

    setSubmitting(true);
    try {
      // posle prijave GuestRoute sam vodi na stranicu sa koje je korisnik dosao
      await login(form.email.trim(), form.password);
    } catch (err) {
      const d = err.response?.data;
      if (err.response?.status === 429 && d?.blockedSeconds) {
        setBlockedUntil(Date.now() + d.blockedSeconds * 1000);
        setNow(Date.now());
        setServerError("Previše neuspešnih pokušaja. Prijava je privremeno blokirana.");
      } else if (d?.attemptsLeft !== undefined) {
        setServerError(`Pogrešan imejl ili lozinka. Preostalo pokušaja: ${d.attemptsLeft}.`);
      } else {
        setServerError(d?.message || "Server nije dostupan. Pokušajte ponovo.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  const mm = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
  const ss = String(secondsLeft % 60).padStart(2, "0");

  return (
    <div className="auth-page">
      <h1>Prijava</h1>
      {info && <p className="info">{info}</p>}
      <form onSubmit={onSubmit} noValidate>
        <label>
          Imejl
          <input name="email" type="email" autoComplete="email" value={form.email} onChange={onChange} />
          {errors.email && <span className="error">{errors.email}</span>}
        </label>
        <label>
          Lozinka
          <input name="password" type="password" autoComplete="current-password" value={form.password} onChange={onChange} />
          {errors.password && <span className="error">{errors.password}</span>}
        </label>
        {serverError && <p className="error">{serverError}</p>}
        {blocked && <p className="error">Pokušajte ponovo za {mm}:{ss}.</p>}
        <button type="submit" disabled={submitting || blocked}>
          {submitting ? "Prijava..." : "Prijavi se"}
        </button>
      </form>
      <p className="muted">Nemate nalog? <Link to="/register">Registrujte se</Link></p>
    </div>
  );
}
