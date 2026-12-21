import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { errorMessage, mediaUrl } from "../api/client";
import {
  createTrail, deleteTrailImage, getTrail, listMountains, updateTrail, uploadTrailImage,
} from "../api/trails";
import useCurrentUser from "../hooks/useCurrentUser";
import { DEPARTURE_TIMES, DIFFICULTIES, FLAGS, SEASONS, TRAIL_TYPES } from "../utils/trailOptions";
import { MAX_STEPS, toNumber, validateTrail } from "../utils/trailValidation";
import { imageError } from "../utils/validation";

const EMPTY = {
  name: "", mountain: "", trailType: "", difficulty: "",
  lengthKm: "", elevationGainM: "", highestPointM: "", peakLatitude: "", peakLongitude: "",
  season: "", departureTime: "", durationHours: "", durationMins: "",
  groupSizeMin: "", groupSizeMax: "", equipment: "", steps: [""],
  isMarked: false, hasWaterSource: false, hasMountainHut: false, kidFriendly: false, petsAllowed: false,
};

function toForm(t) {
  const form = { ...EMPTY };
  for (const key of Object.keys(EMPTY)) {
    if (t[key] !== undefined) form[key] = typeof t[key] === "number" ? String(t[key]) : t[key];
  }
  form.durationHours = String(Math.floor(t.durationMinutes / 60));
  form.durationMins = String(t.durationMinutes % 60);
  form.steps = t.steps.length ? [...t.steps] : [""];
  return form;
}

function toPayload(form) {
  const { durationHours, durationMins, ...rest } = form;
  const payload = { ...rest, steps: form.steps.map((s) => s.trim()) };
  for (const f of ["lengthKm", "elevationGainM", "highestPointM", "peakLatitude", "peakLongitude",
    "groupSizeMin", "groupSizeMax"]) {
    payload[f] = toNumber(form[f]);
  }
  payload.durationMinutes = (toNumber(durationHours) || 0) * 60 + (toNumber(durationMins) || 0);
  return payload;
}

// Greske sa servera: durationMinutes se u formi prikazuje kao "duration"
function mapServerErrors(errors = {}) {
  const { durationMinutes, ...rest } = errors;
  return durationMinutes ? { ...rest, duration: durationMinutes } : rest;
}

export default function TrailFormPage() {
  const { id } = useParams();
  const isEdit = Boolean(id);
  const navigate = useNavigate();
  const { user, loading: userLoading } = useCurrentUser();

  const [form, setForm] = useState(EMPTY);
  const [original, setOriginal] = useState(null);
  const [loadError, setLoadError] = useState("");
  const [errors, setErrors] = useState({});
  const [status, setStatus] = useState("");
  const [saving, setSaving] = useState(false);

  // Slika: nova izabrana (file), ili brisanje postojece (removeImage)
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null); // privremeni URL izabrane slike
  const [removeImage, setRemoveImage] = useState(false);

  useEffect(() => {
    if (!isEdit) return;
    getTrail(id)
      .then((t) => { setOriginal(t); setForm(toForm(t)); })
      .catch((err) => setLoadError(errorMessage(err, "Stazu nije moguće učitati.")));
  }, [id, isEdit]);

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  // Postojeci masivi kao predlozi, da se isti masiv ne upisuje na vise nacina
  const [mountains, setMountains] = useState([]);
  useEffect(() => {
    listMountains().then(setMountains).catch(() => setMountains([]));
  }, []);

  if (userLoading || (isEdit && !original && !loadError)) return <div className="page"><p>Učitavanje...</p></div>;
  if (loadError) return <div className="page"><p className="error">{loadError}</p></div>;
  if (!user) return <div className="page"><p className="error">Morate biti prijavljeni.</p></div>;
  if (!isEdit && user.role !== "AUTOR") {
    return <div className="page"><p className="error">Samo korisnici sa ulogom autora mogu da objave stazu.</p></div>;
  }
  if (isEdit && original.author.id !== user.id) {
    return <div className="page"><p className="error">Samo autor staze može da je menja.</p></div>;
  }

  const onChange = (e) => {
    const { name, type, value, checked } = e.target;
    setForm((f) => ({ ...f, [name]: type === "checkbox" ? checked : value }));
    const key = name.startsWith("duration") ? "duration" : name;
    setErrors((er) => ({ ...er, [key]: undefined }));
  };

  const setSteps = (steps) => {
    setForm((f) => ({ ...f, steps }));
    setErrors((er) => ({ ...er, steps: undefined }));
  };

  function handleFile(e) {
    const chosen = e.target.files[0];
    e.target.value = "";
    if (!chosen) return;
    const err = imageError(chosen);
    setErrors((er) => ({ ...er, image: err || undefined }));
    if (!err) {
      setFile(chosen);
      setPreview(URL.createObjectURL(chosen));
      setRemoveImage(false);
    }
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setStatus("");
    const found = validateTrail(form);
    setErrors(found);
    if (Object.keys(found).length) {
      setStatus("Proverite označena polja.");
      return;
    }

    setSaving(true);
    let saved;
    try {
      saved = isEdit ? await updateTrail(id, toPayload(form)) : await createTrail(toPayload(form));
    } catch (ex) {
      setErrors(mapServerErrors(ex?.response?.data?.errors));
      setStatus(errorMessage(ex, "Staza nije sačuvana."));
      setSaving(false);
      return;
    }

    // Staza je sacuvana; slika ide posebnim zahtevom
    try {
      if (file) await uploadTrailImage(saved.id, file);
      else if (removeImage && saved.imageUrl) await deleteTrailImage(saved.id);
    } catch (ex) {
      setSaving(false);
      if (!isEdit) {
        // da ponovni klik na "Sacuvaj" ne napravi jos jednu stazu
        navigate(`/staze/${saved.id}/izmena`, { replace: true });
      }
      setStatus(`Staza je sačuvana, ali slika nije: ${errorMessage(ex)}`);
      return;
    }
    navigate(`/staze/${saved.id}`);
  }

  const currentImage = preview || (!removeImage && original?.imageUrl ? mediaUrl(original.imageUrl) : null);
  const field = { form, errors, onChange };

  return (
    <div className="page">
      <h1>{isEdit ? "Izmena staze" : "Nova staza"}</h1>
      <form onSubmit={handleSubmit} noValidate>
        <section className="card">
          <h2>Osnovno</h2>
          <Field label="Naziv staze" name="name" maxLength={150}
                 placeholder="Stara planina – uspon na Midžor sa Babinog zuba" {...field} />
          <div className="grid">
            <Field label="Planinski masiv" name="mountain" maxLength={80} placeholder="Kopaonik"
                   list="mountain-options" autoComplete="off" {...field} />
            <datalist id="mountain-options">
              {mountains.map((m) => <option key={m} value={m} />)}
            </datalist>
            <Select label="Tip staze" name="trailType" options={TRAIL_TYPES} {...field} />
            <Select label="Težina" name="difficulty" options={DIFFICULTIES} {...field} />
          </div>
        </section>

        <section className="card">
          <h2>Dužina, uspon i najviša tačka</h2>
          <div className="grid">
            <Field label="Dužina (km)" name="lengthKm" type="number" min="0.1" step="0.1" {...field} />
            <Field label="Ukupan uspon (m)" name="elevationGainM" type="number" min="0" step="1" {...field} />
            <Field label="Najviša tačka (m n.v.)" name="highestPointM" type="number" min="0" step="1" {...field} />
            <Field label="Geografska širina vrha" name="peakLatitude" type="number" step="any"
                   min="-90" max="90" placeholder="43.3958" {...field} />
            <Field label="Geografska dužina vrha" name="peakLongitude" type="number" step="any"
                   min="-180" max="180" placeholder="22.6772" {...field} />
          </div>
          <p className="muted small">Koordinate najviše tačke su obavezne, koriste se za vremensku prognozu na vrhu.</p>
        </section>

        <section className="card">
          <h2>Kada i sa kim</h2>
          <div className="grid">
            <Select label="Preporučena sezona" name="season" options={SEASONS} {...field} />
            <Select label="Doba dana za polazak" name="departureTime" options={DEPARTURE_TIMES} {...field} />
            <div className="field">
              <span>Procenjeno trajanje</span>
              <div className="row tight">
                <input name="durationHours" type="number" min="0" step="1" value={form.durationHours}
                       onChange={onChange} aria-invalid={!!errors.duration} aria-label="Sati" />
                <span>h</span>
                <input name="durationMins" type="number" min="0" max="59" step="1" value={form.durationMins}
                       onChange={onChange} aria-invalid={!!errors.duration} aria-label="Minuti" />
                <span>min</span>
              </div>
              {errors.duration && <span className="error">{errors.duration}</span>}
            </div>
            <Field label="Grupa: najmanje osoba" name="groupSizeMin" type="number" min="1" max="100" step="1" {...field} />
            <Field label="Grupa: najviše osoba" name="groupSizeMax" type="number" min="1" max="100" step="1" {...field} />
          </div>
        </section>

        <section className="card">
          <h2>Oprema i ruta</h2>
          <label className="field">
            <span>Potrebna oprema</span>
            <textarea name="equipment" rows={3} maxLength={2000} value={form.equipment} onChange={onChange}
                      aria-invalid={!!errors.equipment} placeholder="Planinarske cipele, vetrovka, 2 l vode..." />
            {errors.equipment && <span className="error">{errors.equipment}</span>}
          </label>
          <StepsEditor steps={form.steps} onChange={setSteps} error={errors.steps} />
        </section>

        <section className="card">
          <h2>Dodatne oznake</h2>
          <div className="grid">
            {FLAGS.map((f) => (
              <label key={f.name} className="checkbox">
                <input type="checkbox" name={f.name} checked={form[f.name]} onChange={onChange} />
                {f.label}
              </label>
            ))}
          </div>
        </section>

        <section className="card">
          <h2>Slika staze <span className="muted small">(opciono)</span></h2>
          {currentImage && <img className="trail-image" src={currentImage} alt="Slika staze" />}
          <div className="row">
            <label className="button secondary">
              {currentImage ? "Promeni sliku" : "Izaberi sliku"}
              <input type="file" accept="image/jpeg,image/png,image/gif,image/webp" hidden onChange={handleFile} />
            </label>
            {currentImage && (
              <button type="button" className="secondary" onClick={() => { setFile(null); setPreview(null); setRemoveImage(true); }}>
                Ukloni sliku
              </button>
            )}
          </div>
          {errors.image && <p className="error">{errors.image}</p>}
        </section>

        <div className="row">
          <button type="submit" disabled={saving}>
            {saving ? "Čuvanje..." : isEdit ? "Sačuvaj izmene" : "Objavi stazu"}
          </button>
          <Link to={isEdit ? `/staze/${id}` : "/staze"}>Odustani</Link>
          {status && <span className="error">{status}</span>}
        </div>
      </form>
    </div>
  );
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

function Select({ label, name, options, form, errors, onChange }) {
  return (
    <label className="field">
      <span>{label}</span>
      <select name={name} value={form[name]} onChange={onChange} aria-invalid={!!errors[name]}>
        <option value="">— izaberite —</option>
        {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
      {errors[name] && <span className="error">{errors[name]}</span>}
    </label>
  );
}

function StepsEditor({ steps, onChange, error }) {
  const update = (i, value) => onChange(steps.map((s, j) => (j === i ? value : s)));
  const remove = (i) => onChange(steps.filter((_, j) => j !== i));
  const move = (i, delta) => {
    const next = [...steps];
    [next[i], next[i + delta]] = [next[i + delta], next[i]];
    onChange(next);
  };

  return (
    <div className="field">
      <span>Opis rute po deonicama</span>
      <ol className="steps-editor">
        {steps.map((s, i) => (
          <li key={i}>
            <textarea rows={2} maxLength={1000} value={s} onChange={(e) => update(i, e.target.value)}
                      placeholder={i === 0 ? "Babin zub – Zekina čuka, oko 1 h blagog uspona" : "Sledeća deonica"} />
            <div className="step-actions">
              <button type="button" className="secondary" onClick={() => move(i, -1)} disabled={i === 0}
                      aria-label="Pomeri gore">↑</button>
              <button type="button" className="secondary" onClick={() => move(i, 1)} disabled={i === steps.length - 1}
                      aria-label="Pomeri dole">↓</button>
              <button type="button" className="secondary" onClick={() => remove(i)} disabled={steps.length === 1}
                      aria-label="Ukloni deonicu">✕</button>
            </div>
          </li>
        ))}
      </ol>
      <div>
        <button type="button" className="secondary" onClick={() => onChange([...steps, ""])}
                disabled={steps.length >= MAX_STEPS}>
          + Dodaj deonicu
        </button>
      </div>
      {error && <span className="error">{error}</span>}
    </div>
  );
}
