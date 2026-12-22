import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { errorMessage } from "../../api/client";
import { deleteRating, getRating, rateTrail } from "../../api/interactions";
import { useAuth } from "../../context/useAuth";

const STARS = [1, 2, 3, 4, 5];

// Prosek i broj ocena; prijavljeni korisnik (koji nije autor) bira svoju ocenu klikom na zvezdicu
export default function TrailRating({ trailId, authorId }) {
  const { user } = useAuth();
  const [rating, setRating] = useState(null);
  const [hover, setHover] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  // ponovo ucitaj kad se korisnik prijavi/odjavi, da "mine" bude njegova ocena
  const userId = user?.id;
  useEffect(() => {
    getRating(trailId)
      .then(setRating)
      .catch((err) => setError(errorMessage(err, "Ocene nije moguće učitati.")));
  }, [trailId, userId]);

  async function run(action) {
    setBusy(true);
    setError("");
    try {
      setRating(await action());
    } catch (err) {
      setError(err?.response?.data?.errors?.value || errorMessage(err, "Ocena nije sačuvana."));
    } finally {
      setBusy(false);
    }
  }

  if (!rating) return error ? <p className="error">{error}</p> : null;

  const canRate = user && user.id !== authorId;
  const shown = hover || rating.mine || 0;

  return (
    <div className="rating">
      <div className="row tight">
        <span className="stars" aria-label={`Prosečna ocena ${rating.average ?? "nema"}`}>
          {STARS.map((s) => (
            <span key={s} className={rating.average >= s - 0.25 ? "star on" : "star"}>★</span>
          ))}
        </span>
        <strong>{rating.average !== null ? rating.average.toFixed(1) : "–"}</strong>
        <span className="muted small">
          {rating.count === 0 ? "još nema ocena" : `(${rating.count} ${ratingWord(rating.count)})`}
        </span>
      </div>

      {canRate && (
        <div className="row tight">
          <span className="small">{rating.mine ? "Vaša ocena:" : "Ocenite stazu:"}</span>
          <span className="stars pick" onMouseLeave={() => setHover(0)}>
            {STARS.map((s) => (
              <button key={s} type="button" className={s <= shown ? "star on" : "star"} disabled={busy}
                      title={`${s} / 5`} aria-label={`Ocena ${s}`}
                      onMouseEnter={() => setHover(s)} onClick={() => run(() => rateTrail(trailId, s))}>
                ★
              </button>
            ))}
          </span>
          {rating.mine && (
            <button type="button" className="btn-link small" disabled={busy}
                    onClick={() => run(() => deleteRating(trailId))}>
              Povuci ocenu
            </button>
          )}
        </div>
      )}
      {user && !canRate && <p className="muted small">Svoju stazu ne možete da ocenite.</p>}
      {!user && <p className="muted small"><Link to="/login">Prijavite se</Link> da biste ocenili stazu.</p>}
      {error && <p className="error">{error}</p>}
    </div>
  );
}

// 1 ocena, 2-4 ocene, 5 ocena (ali 11-14 ocena)
function ratingWord(n) {
  const last = n % 10, lastTwo = n % 100;
  if (last >= 2 && last <= 4 && (lastTwo < 12 || lastTwo > 14)) return "ocene";
  return "ocena";
}
