import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { errorMessage } from "../api/client";
import { listMyFavorites } from "../api/interactions";
import { TrailCard } from "./TrailListPage";

const PER_PAGE = 12;

// Moje omiljene staze (poslednja dodata prva)
export default function FavoritesPage() {
  const [params, setParams] = useSearchParams();
  const page = Math.max(Number(params.get("page")) || 1, 1);
  const [loaded, setLoaded] = useState({ page: null, data: null, error: "" });

  useEffect(() => {
    listMyFavorites({ page, perPage: PER_PAGE })
      .then((data) => setLoaded({ page, data, error: "" }))
      .catch((err) => setLoaded({ page, data: null, error: errorMessage(err, "Omiljene staze nije moguće učitati.") }));
  }, [page]);

  const data = loaded.page === page ? loaded.data : null;
  const error = loaded.page === page ? loaded.error : "";

  return (
    <div className="page">
      <h1>Moje omiljene staze</h1>
      {error && <p className="error">{error}</p>}
      {!data && !error && <p>Učitavanje...</p>}
      {data?.total === 0 && (
        <p className="muted">
          Još nemate omiljenih staza. Na stranici staze kliknite „♡ Dodaj u omiljene". <Link to="/staze">Pogledaj staze</Link>
        </p>
      )}
      {data?.total > 0 && (
        <>
          <p className="muted small">Ukupno: {data.total}</p>
          <div className="trail-grid">
            {data.trails.map((t) => <TrailCard key={t.id} trail={t} />)}
          </div>
          {data.pages > 1 && (
            <div className="row pager">
              <button type="button" className="secondary" disabled={page <= 1}
                      onClick={() => setParams({ page: String(page - 1) })}>‹ Prethodna</button>
              <span className="muted small">Strana {page} od {data.pages}</span>
              <button type="button" className="secondary" disabled={page >= data.pages}
                      onClick={() => setParams({ page: String(page + 1) })}>Sledeća ›</button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
