import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { errorMessage, mediaUrl } from "../api/client";
import { deleteTrail, getTrail } from "../api/trails";
import Avatar from "../components/Avatar";
import FavoriteButton from "../components/interactions/FavoriteButton";
import TrailComments from "../components/interactions/TrailComments";
import TrailRating from "../components/interactions/TrailRating";
import { useAuth } from "../context/useAuth";
import { formatDate } from "../utils/format";
import {
  DEPARTURE_TIMES, DIFFICULTIES, FLAGS, formatDuration, labelOf, SEASONS, TRAIL_TYPES,
} from "../utils/trailOptions";

export default function TrailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  // Rezultat ucitavanja pamti i id, da posle prelaska na drugu stazu ne prikaze staru
  const [loaded, setLoaded] = useState({ id: null, trail: null, error: "" });
  const [confirming, setConfirming] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState("");

  useEffect(() => {
    getTrail(id)
      .then((trail) => setLoaded({ id, trail, error: "" }))
      .catch((err) => setLoaded({ id, trail: null, error: errorMessage(err, "Stazu nije moguće učitati.") }));
  }, [id]);

  const trail = loaded.id === id ? loaded.trail : null;
  const error = loaded.id === id ? loaded.error : "";

  async function handleDelete() {
    setDeleting(true);
    setDeleteError("");
    try {
      await deleteTrail(id);
      navigate("/staze", { replace: true });
    } catch (ex) {
      setDeleteError(errorMessage(ex, "Staza nije obrisana."));
      setDeleting(false);
    }
  }

  if (error) return <div className="page"><p className="error">{error}</p><Link to="/staze">‹ Sve staze</Link></div>;
  if (!trail) return <div className="page"><p>Učitavanje...</p></div>;

  const isOwner = user?.id === trail.author.id;
  const flags = FLAGS.filter((f) => trail[f.name]);

  return (
    <div className="page">
      <Link to="/staze" className="small">‹ Sve staze</Link>

      <section className="card trail-hero">
        {trail.imageUrl && <img className="trail-image" src={mediaUrl(trail.imageUrl)} alt={trail.name} />}
        <h1>{trail.name}</h1>
        <p className="muted">
          {trail.mountain} · {labelOf(TRAIL_TYPES, trail.trailType)} ·{" "}
          <span className={`badge diff-${trail.difficulty.toLowerCase()}`}>{labelOf(DIFFICULTIES, trail.difficulty)}</span>
        </p>
        <div className="row">
          <Avatar user={trail.author} size={32} />
          <span>{trail.author.firstName} {trail.author.lastName}</span>
          <span className="muted small">· objavljeno {formatDate(trail.createdAt)}</span>
        </div>

        <div className="row interactions">
          <TrailRating trailId={trail.id} authorId={trail.author.id} />
          <span className="grow" />
          <FavoriteButton trailId={trail.id} authorId={trail.author.id} />
        </div>

        {isOwner && (
          <div className="row">
            <Link className="button secondary" to={`/staze/${trail.id}/izmena`}>Izmeni stazu</Link>
            {!confirming && (
              <button type="button" className="danger" onClick={() => setConfirming(true)}>Obriši stazu</button>
            )}
            {confirming && (
              <>
                <span>Da li sigurno želite da obrišete stazu?</span>
                <button type="button" className="danger" onClick={handleDelete} disabled={deleting}>
                  {deleting ? "Brisanje..." : "Da, obriši"}
                </button>
                <button type="button" className="secondary" onClick={() => setConfirming(false)} disabled={deleting}>
                  Odustani
                </button>
              </>
            )}
            {deleteError && <span className="error">{deleteError}</span>}
          </div>
        )}
      </section>

      <section className="card">
        <h2>Osnovni podaci</h2>
        <dl className="facts">
          <Fact label="Dužina" value={`${trail.lengthKm} km`} />
          <Fact label="Ukupan uspon" value={`${trail.elevationGainM} m`} />
          <Fact label="Najviša tačka" value={`${trail.highestPointM} m n.v.`} />
          <Fact label="Koordinate vrha" value={`${trail.peakLatitude}, ${trail.peakLongitude}`} />
          <Fact label="Procenjeno trajanje" value={formatDuration(trail.durationMinutes)} />
          <Fact label="Preporučena sezona" value={labelOf(SEASONS, trail.season)} />
          <Fact label="Polazak" value={labelOf(DEPARTURE_TIMES, trail.departureTime)} />
          <Fact label="Veličina grupe" value={trail.groupSizeMin === trail.groupSizeMax
            ? `${trail.groupSizeMin}` : `${trail.groupSizeMin}–${trail.groupSizeMax} osoba`} />
        </dl>
        {flags.length > 0 && (
          <div className="row">
            {flags.map((f) => <span key={f.name} className="tag">✓ {f.label}</span>)}
          </div>
        )}
      </section>

      <section className="card">
        <h2>Potrebna oprema</h2>
        <p className="pre-line">{trail.equipment}</p>
      </section>

      <section className="card">
        <h2>Opis rute po deonicama</h2>
        <ol className="steps">
          {trail.steps.map((s, i) => <li key={i} className="pre-line">{s}</li>)}
        </ol>
      </section>

      <TrailComments key={trail.id} trailId={trail.id} />

      {/* Ovde ostali dodaju: uslovi na vrhu, dnevnik prelazaka */}
    </div>
  );
}

function Fact({ label, value }) {
  return (
    <div>
      <dt className="muted small">{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}
