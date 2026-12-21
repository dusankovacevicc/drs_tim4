import { useEffect, useState } from "react";
import { approveRoleRequest, listRoleRequests, rejectRoleRequest } from "../../api/admin";
import { errorMessage } from "../../api/client";
import AdminNav from "../../components/AdminNav";
import Avatar from "../../components/Avatar";
import { useSocketEvent } from "../../realtime/socket";
import { formatDateTime } from "../../utils/format";

const STATUS_LABELS = { PENDING: "Na čekanju", APPROVED: "Odobren", REJECTED: "Odbijen" };

export default function AdminRequestsPage() {
  const [status, setStatus] = useState("PENDING");
  const [requests, setRequests] = useState(null);
  const [error, setError] = useState("");
  const [fresh, setFresh] = useState(() => new Set()); // id-jevi stigli preko WebSocket-a

  function changeStatus(next) {
    if (next === status) return;
    setRequests(null);
    setStatus(next);
  }

  function handleDecided(req) {
    setRequests((list) => list && (status === "PENDING"
      ? list.filter((r) => r.id !== req.id)
      : list.map((r) => (r.id === req.id ? req : r))));
  }

  // Nov zahtev stize u realnom vremenu
  useSocketEvent("role_request:new", (req) => {
    setRequests((list) => (list && !list.some((r) => r.id === req.id) ? [req, ...list] : list));
    setFresh((s) => new Set(s).add(req.id));
  });

  // Odluka (i drugog admina) i obrisan korisnik
  useSocketEvent("role_request:decided", (req) => {
    setRequests((list) => list && (status === "PENDING"
      ? list.filter((r) => r.id !== req.id)
      : list.map((r) => (r.id === req.id ? req : r))));
  });
  useSocketEvent("role_request:removed", ({ id }) => {
    setRequests((list) => list && list.filter((r) => r.id !== id));
  });

  useEffect(() => {
    listRoleRequests(status)
      .then((list) => { setRequests(list); setError(""); })
      .catch((err) => setError(errorMessage(err, "Zahteve nije moguće učitati.")));
  }, [status]);

  return (
    <div className="page">
      <h1>Admin panel</h1>
      <AdminNav />
      <div className="row tabs">
        <button type="button" className={status === "PENDING" ? "" : "secondary"} onClick={() => changeStatus("PENDING")}>
          Na čekanju{status === "PENDING" && requests ? ` (${requests.length})` : ""}
        </button>
        <button type="button" className={status === "ALL" ? "" : "secondary"} onClick={() => changeStatus("ALL")}>
          Svi zahtevi
        </button>
      </div>

      {error && <p className="error">{error}</p>}
      {!requests && !error && <p>Učitavanje...</p>}
      {requests?.length === 0 && <p className="muted">Nema zahteva.</p>}

      {requests?.map((req) => (
        <RequestCard key={req.id} req={req} isNew={fresh.has(req.id)} onDecided={handleDecided} />
      ))}
    </div>
  );
}

function RequestCard({ req, isNew, onDecided }) {
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function run(action) {
    setBusy(true);
    setError("");
    try {
      onDecided(await action());
    } catch (err) {
      setError(err?.response?.data?.errors?.reason || errorMessage(err));
      setBusy(false);
    }
  }

  function handleReject(e) {
    e.preventDefault();
    const text = reason.trim();
    if (text.length < 3) return setError("Unesite razlog odbijanja (bar 3 karaktera).");
    if (text.length > 500) return setError("Najviše 500 karaktera.");
    run(() => rejectRoleRequest(req.id, text));
  }

  const u = req.user;
  return (
    <article className={`card request ${isNew ? "request-new" : ""}`}>
      <div className="request-head">
        {u && <Avatar user={u} size={44} />}
        <div className="grow">
          <strong>{u ? `${u.firstName} ${u.lastName}` : "Obrisan korisnik"}</strong>
          {isNew && <span className="badge badge-new">novo</span>}
          <div className="muted small">{u?.email} · poslato {formatDateTime(req.createdAt)}</div>
        </div>
        <span className={`badge badge-${req.status.toLowerCase()}`}>{STATUS_LABELS[req.status]}</span>
      </div>

      {req.message && <p className="request-message">„{req.message}“</p>}
      {req.status === "REJECTED" && <p className="muted">Razlog odbijanja: {req.rejectionReason}</p>}
      {req.decidedAt && <p className="muted small">Odlučeno {formatDateTime(req.decidedAt)}</p>}

      {req.status === "PENDING" && !rejecting && (
        <div className="row">
          <button type="button" disabled={busy} onClick={() => run(() => approveRoleRequest(req.id))}>Odobri</button>
          <button type="button" className="danger" disabled={busy} onClick={() => setRejecting(true)}>Odbij</button>
        </div>
      )}

      {req.status === "PENDING" && rejecting && (
        <form onSubmit={handleReject} noValidate>
          <label className="field">
            <span>Razlog odbijanja (šalje se korisniku imejlom)</span>
            <textarea rows={2} maxLength={500} value={reason} autoFocus
                      onChange={(e) => { setReason(e.target.value); setError(""); }} />
          </label>
          <div className="row">
            <button type="submit" className="danger" disabled={busy}>Potvrdi odbijanje</button>
            <button type="button" className="secondary" disabled={busy}
                    onClick={() => { setRejecting(false); setError(""); }}>
              Otkaži
            </button>
          </div>
        </form>
      )}
      {error && <p className="error">{error}</p>}
    </article>
  );
}
