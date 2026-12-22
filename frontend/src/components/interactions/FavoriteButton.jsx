import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { errorMessage } from "../../api/client";
import { addFavorite, getFavorite, removeFavorite } from "../../api/interactions";
import { useAuth } from "../../context/useAuth";

// Srce: dodaje/uklanja stazu iz omiljenih i pokazuje koliko je korisnika ima u omiljenim
export default function FavoriteButton({ trailId, authorId }) {
  const { user } = useAuth();
  const [favorite, setFavorite] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const userId = user?.id;
  useEffect(() => {
    getFavorite(trailId)
      .then(setFavorite)
      .catch((err) => setError(errorMessage(err, "Omiljene nije moguće učitati.")));
  }, [trailId, userId]);

  async function toggle() {
    setBusy(true);
    setError("");
    try {
      setFavorite(await (favorite.isFavorite ? removeFavorite(trailId) : addFavorite(trailId)));
    } catch (err) {
      setError(errorMessage(err, "Izmena nije sačuvana."));
    } finally {
      setBusy(false);
    }
  }

  if (!favorite) return error ? <span className="error">{error}</span> : null;

  const count = <span className="muted small">{favorite.count} u omiljenim</span>;
  if (!user) {
    return <span className="row tight">♡ {count} <Link className="small" to="/login">Prijavite se</Link></span>;
  }
  if (user.id === authorId) return <span className="row tight">♡ {count}</span>;

  return (
    <span className="row tight">
      <button type="button" className={favorite.isFavorite ? "fav-btn on" : "fav-btn"} disabled={busy}
              onClick={toggle} aria-pressed={favorite.isFavorite}>
        {favorite.isFavorite ? "♥ U omiljenim" : "♡ Dodaj u omiljene"}
      </button>
      {count}
      {error && <span className="error">{error}</span>}
    </span>
  );
}
