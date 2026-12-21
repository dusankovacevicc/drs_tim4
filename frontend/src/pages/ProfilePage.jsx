import { useEffect, useRef, useState } from "react";
import { errorMessage } from "../api/client";
import {
  deleteProfileImage,
  getMyRoleRequest,
  sendRoleRequest,
  updateProfile,
  uploadProfileImage,
} from "../api/users";
import Avatar from "../components/Avatar";
import { useAuth } from "../context/useAuth";
import { useSocketEvent } from "../realtime/socket";
import { formatDate, formatDateTime, ROLE_LABELS } from "../utils/format";
import { GENDERS, imageError, validateProfile } from "../utils/validation";

const EMPTY_PASSWORDS = { currentPassword: "", newPassword: "", confirmPassword: "" };

function toForm(user) {
  return {
    firstName: user.firstName,
    lastName: user.lastName,
    email: user.email,
    birthDate: user.birthDate,
    gender: user.gender,
    country: user.country,
    street: user.street,
    streetNumber: user.streetNumber,
    ...EMPTY_PASSWORDS,
  };
}

function Field({ label, name, form, errors, onChange, type = "text", ...rest }) {
  return (
    <label className="field">
      <span>{label}</span>
      <input name={name} type={type} value={form[name]} onChange={onChange}
             aria-invalid={!!errors[name]} {...rest} />
      {errors[name] && <span className="error">{errors[name]}</span>}
    </label>
  );
}

export default function ProfilePage() {
  // Korisnik iz AuthContext-a: posle izmene se osvezi i navbar. Ruta je zasticena (ProtectedRoute).
  const { user, setUser } = useAuth();

  return (
    <div className="page">
      <h1>Moj profil</h1>
      <ProfileImage user={user} onChange={setUser} />
      <ProfileForm user={user} onSaved={setUser} />
      <AuthorRequest user={user} />
    </div>
  );
}

function ProfileImage({ user, onChange }) {
  const input = useRef(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function handleFile(e) {
    const file = e.target.files[0];
    e.target.value = "";
    const err = imageError(file);
    if (err) return setError(err);
    setError("");
    setBusy(true);
    try {
      onChange(await uploadProfileImage(file));
    } catch (ex) {
      setError(errorMessage(ex, "Slika nije sačuvana."));
    } finally {
      setBusy(false);
    }
  }

  async function handleRemove() {
    setBusy(true);
    try {
      onChange(await deleteProfileImage());
    } catch (ex) {
      setError(errorMessage(ex));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card profile-head">
      <Avatar user={user} size={96} />
      <div>
        <h2>{user.firstName} {user.lastName}</h2>
        <p className="muted">
          {ROLE_LABELS[user.role]} · član od {formatDate(user.createdAt)}
        </p>
        <div className="row">
          <button type="button" onClick={() => input.current.click()} disabled={busy}>
            {user.profileImageUrl ? "Promeni sliku" : "Dodaj sliku"}
          </button>
          {user.profileImageUrl && (
            <button type="button" className="secondary" onClick={handleRemove} disabled={busy}>
              Ukloni sliku
            </button>
          )}
        </div>
        <input ref={input} type="file" accept="image/jpeg,image/png,image/gif,image/webp" hidden
               onChange={handleFile} data-testid="profile-image-input" />
        {error && <p className="error">{error}</p>}
      </div>
    </section>
  );
}

function ProfileForm({ user, onSaved }) {
  const [form, setForm] = useState(() => toForm(user));
  const [errors, setErrors] = useState({});
  const [status, setStatus] = useState({ type: "", text: "" });
  const [saving, setSaving] = useState(false);

  const onChange = (e) => {
    setForm((f) => ({ ...f, [e.target.name]: e.target.value }));
    setErrors((er) => ({ ...er, [e.target.name]: undefined }));
  };

  async function handleSubmit(e) {
    e.preventDefault();
    setStatus({ type: "", text: "" });
    const found = validateProfile(form);
    setErrors(found);
    if (Object.keys(found).length) return;

    const { confirmPassword: _, ...payload } = form;
    if (!payload.newPassword) {
      delete payload.newPassword;
      delete payload.currentPassword;
    }
    setSaving(true);
    try {
      const updated = await updateProfile(payload);
      onSaved(updated);
      setForm(toForm(updated));
      setStatus({ type: "ok", text: "Profil je sačuvan." });
    } catch (ex) {
      setErrors(ex?.response?.data?.errors || {});
      setStatus({ type: "error", text: errorMessage(ex, "Profil nije sačuvan.") });
    } finally {
      setSaving(false);
    }
  }

  const props = { form, errors, onChange };
  return (
    <form className="card" onSubmit={handleSubmit} noValidate>
      <h2>Lični podaci</h2>
      <div className="grid">
        <Field label="Ime" name="firstName" maxLength={50} {...props} />
        <Field label="Prezime" name="lastName" maxLength={50} {...props} />
        <Field label="Email" name="email" type="email" maxLength={120} {...props} />
        <Field label="Datum rođenja" name="birthDate" type="date" {...props} />
        <label className="field">
          <span>Pol</span>
          <select name="gender" value={form.gender} onChange={onChange}>
            {GENDERS.map((g) => <option key={g.value} value={g.value}>{g.label}</option>)}
          </select>
          {errors.gender && <span className="error">{errors.gender}</span>}
        </label>
        <Field label="Država" name="country" maxLength={60} {...props} />
        <Field label="Ulica" name="street" maxLength={100} {...props} />
        <Field label="Broj" name="streetNumber" maxLength={10} {...props} />
      </div>

      <h3>Promena lozinke <span className="muted">(opciono)</span></h3>
      <div className="grid">
        <Field label="Trenutna lozinka" name="currentPassword" type="password" autoComplete="current-password" {...props} />
        <Field label="Nova lozinka" name="newPassword" type="password" autoComplete="new-password" {...props} />
        <Field label="Ponovi novu lozinku" name="confirmPassword" type="password" autoComplete="new-password" {...props} />
      </div>

      <div className="row">
        <button type="submit" disabled={saving}>{saving ? "Čuvanje..." : "Sačuvaj izmene"}</button>
        {status.text && <span className={status.type === "ok" ? "success" : "error"}>{status.text}</span>}
      </div>
    </form>
  );
}

const STATUS_LABELS = { PENDING: "na čekanju", APPROVED: "odobren", REJECTED: "odbijen" };

function AuthorRequest({ user }) {
  const { setUser } = useAuth();
  const [request, setRequest] = useState(undefined); // undefined = ucitava se, null = nema zahteva
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);

  useEffect(() => {
    getMyRoleRequest().then(setRequest).catch(() => setRequest(null));
  }, []);

  // Admin je odlucio: status i uloga (i u navbaru) se menjaju bez osvezavanja stranice
  useSocketEvent("role_request:decided", (data) => {
    setRequest(data);
    setUser((u) => (u ? { ...u, role: data.role } : u));
  });

  if (user.role === "ADMIN") return null;

  if (user.role === "AUTOR") {
    return (
      <section className="card">
        <h2>Uloga autora</h2>
        <p className="success">Verifikovani ste kao autor i možete da objavljujete staze.</p>
      </section>
    );
  }

  async function handleSubmit(e) {
    e.preventDefault();
    if (message.length > 500) return setError("Najviše 500 karaktera.");
    setError("");
    setSending(true);
    try {
      setRequest(await sendRoleRequest(message.trim()));
      setMessage("");
    } catch (ex) {
      setError(ex?.response?.data?.errors?.message || errorMessage(ex, "Zahtev nije poslat."));
    } finally {
      setSending(false);
    }
  }

  const canSend = request !== undefined && request?.status !== "PENDING";
  return (
    <section className="card">
      <h2>Postani autor</h2>
      <p className="muted">Autori mogu da objavljuju nove planinarske staze. Zahtev odobrava administrator.</p>

      {request && (
        <div className={`notice notice-${request.status.toLowerCase()}`}>
          Vaš zahtev od {formatDateTime(request.createdAt)} je <strong>{STATUS_LABELS[request.status]}</strong>.
          {request.status === "REJECTED" && request.rejectionReason && (
            <div>Razlog: {request.rejectionReason}</div>
          )}
        </div>
      )}

      {canSend && (
        <form onSubmit={handleSubmit} noValidate>
          <label className="field">
            <span>Poruka administratoru (opciono)</span>
            <textarea rows={3} maxLength={500} value={message} onChange={(e) => setMessage(e.target.value)}
                      placeholder="Npr. iskustvo, planinarsko društvo, staze koje želite da objavite..." />
            <span className="muted small">{message.length}/500</span>
          </label>
          <button type="submit" disabled={sending}>
            {request?.status === "REJECTED" ? "Pošalji novi zahtev" : "Pošalji zahtev"}
          </button>
          {error && <p className="error">{error}</p>}
        </form>
      )}
    </section>
  );
}
