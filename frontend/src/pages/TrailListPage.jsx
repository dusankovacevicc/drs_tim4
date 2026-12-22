import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { errorMessage, mediaUrl } from "../api/client";
import { listMountains, listTrails } from "../api/trails";
import { useAuth } from "../context/useAuth";
import { DIFFICULTIES, formatDuration, labelOf, TRAIL_TYPES } from "../utils/trailOptions";

const PER_PAGE = 12;
const FILTERS = ["q", "mountain", "difficulty", "trailType"];

export default function TrailListPage() {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [mountains, setMountains] = useState([]);
  const [search, setSearch] = useState(searchParams.get("q") ?? "");

  const page = Number(searchParams.get("page")) || 1;
  const paramsKey = searchParams.toString();

  useEffect(() => {
    listMountains().then(setMountains).catch(() => setMountains([]));
  }, []);

  // Filteri su u URL-u (?mountain=Tara&page=2), pa rade i dugme "nazad" i deljenje linka
  useEffect(() => {
    const url = new URLSearchParams(paramsKey);
    const params = { page: Number(url.get("page")) || 1, perPage: PER_PAGE };
    for (const f of FILTERS) {
      const v = url.get(f);
      if (v) params[f] = v;
    }
    let active = true;
    listTrails(params)
      .then((d) => { if (active) { setData(d); setError(""); } })
      .catch((err) => active && setError(errorMessage(err, "Staze nije moguće učitati.")));
    return () => { active = false; };
  }, [paramsKey]);

  function setFilter(name, value) {
    const next = new URLSearchParams(searchParams);
    if (value) next.set(name, value);
    else next.delete(name);
    next.delete("page");
    setSearchParams(next);
  }

  function goToPage(p) {
    const next = new URLSearchParams(searchParams);
    next.set("page", p);
    setSearchParams(next);
  }

  return (
    <div className="page">
      <div className="row">
        <h1 className="grow">Planinarske staze</h1>
        {user?.role === "AUTOR" && <Link className="button" to="/staze/nova">+ Nova staza</Link>}
      </div>

      <form className="card row" onSubmit={(e) => { e.preventDefault(); setFilter("q", search.trim()); }}>
        <input className="grow" placeholder="Pretraga po nazivu" value={search}
               onChange={(e) => setSearch(e.target.value)} maxLength={150} />
        <select value={searchParams.get("mountain") ?? ""} onChange={(e) => setFilter("mountain", e.target.value)}>
          <option value="">Svi masivi</option>
          {mountains.map((m) => <option key={m} value={m}>{m}</option>)}
        </select>
        <select value={searchParams.get("difficulty") ?? ""} onChange={(e) => setFilter("difficulty", e.target.value)}>
          <option value="">Sve težine</option>
          {DIFFICULTIES.map((d) => <option key={d.value} value={d.value}>{d.label}</option>)}
        </select>
        <select value={searchParams.get("trailType") ?? ""} onChange={(e) => setFilter("trailType", e.target.value)}>
          <option value="">Svi tipovi</option>
          {TRAIL_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
        </select>
        <button type="submit">Traži</button>
      </form>

      {error && <p className="error">{error}</p>}
      {!data && !error && <p>Učitavanje...</p>}
      {data && data.trails.length === 0 && <p className="muted">Nema staza za izabrane filtere.</p>}

      {data && data.trails.length > 0 && (
        <>
          <p className="muted small">Ukupno staza: {data.total}</p>
          <div className="trail-grid">
            {data.trails.map((t) => <TrailCard key={t.id} trail={t} />)}
          </div>
          {data.pages > 1 && (
            <div className="row pager">
              <button type="button" className="secondary" disabled={page <= 1} onClick={() => goToPage(page - 1)}>
                ‹ Prethodna
              </button>
              <span>Strana {data.page} od {data.pages}</span>
              <button type="button" className="secondary" disabled={page >= data.pages} onClick={() => goToPage(page + 1)}>
                Sledeća ›
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}

// Koristi se i na stranici "Moje omiljene staze"
export function TrailCard({ trail }) {
  return (
    <Link to={`/staze/${trail.id}`} className="trail-card">
      {trail.imageUrl
        ? <img src={mediaUrl(trail.imageUrl)} alt="" />
        : <div className="trail-card-placeholder" aria-hidden="true">⛰</div>}
      <div className="trail-card-body">
        <h3>{trail.name}</h3>
        <p className="muted small">{trail.mountain} · {labelOf(TRAIL_TYPES, trail.trailType)}</p>
        <p className="small">
          <span className={`badge diff-${trail.difficulty.toLowerCase()}`}>{labelOf(DIFFICULTIES, trail.difficulty)}</span>
          {" "}{trail.lengthKm} km · ↑{trail.elevationGainM} m · {formatDuration(trail.durationMinutes)}
        </p>
        <p className="muted small">Autor: {trail.author.firstName} {trail.author.lastName}</p>
      </div>
    </Link>
  );
}
