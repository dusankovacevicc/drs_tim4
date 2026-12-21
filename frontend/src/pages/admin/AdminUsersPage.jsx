import { useEffect, useState } from "react";
import { deleteUser, listUsers } from "../../api/admin";
import { errorMessage } from "../../api/client";
import AdminNav from "../../components/AdminNav";
import Avatar from "../../components/Avatar";
import { formatDate, ROLE_LABELS } from "../../utils/format";

export default function AdminUsersPage() {
  const [users, setUsers] = useState(null);
  const [query, setQuery] = useState("");
  const [role, setRole] = useState("");
  const [error, setError] = useState("");
  const [deleting, setDeleting] = useState(null);

  useEffect(() => {
    // mala pauza da se ne salje zahtev na svako slovo
    const t = setTimeout(() => {
      listUsers({ q: query.trim() || undefined, role: role || undefined })
        .then((list) => { setUsers(list); setError(""); })
        .catch((err) => setError(errorMessage(err, "Korisnike nije moguće učitati.")));
    }, 250);
    return () => clearTimeout(t);
  }, [query, role]);

  async function handleDelete(user) {
    if (!window.confirm(`Obrisati nalog ${user.firstName} ${user.lastName} (${user.email})? Ovo se ne može poništiti.`)) {
      return;
    }
    setDeleting(user.id);
    try {
      await deleteUser(user.id);
      setUsers((list) => list.filter((u) => u.id !== user.id));
    } catch (err) {
      setError(errorMessage(err, "Nalog nije obrisan."));
    } finally {
      setDeleting(null);
    }
  }

  return (
    <div className="page">
      <h1>Admin panel</h1>
      <AdminNav />
      <div className="row filters">
        <input type="search" placeholder="Pretraga po imenu ili imejlu" value={query}
               onChange={(e) => setQuery(e.target.value)} />
        <select value={role} onChange={(e) => setRole(e.target.value)}>
          <option value="">Sve uloge</option>
          {Object.entries(ROLE_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
        {users && <span className="muted">Ukupno: {users.length}</span>}
      </div>

      {error && <p className="error">{error}</p>}
      {!users && !error && <p>Učitavanje...</p>}
      {users?.length === 0 && <p className="muted">Nema korisnika za zadate uslove.</p>}

      {users?.length > 0 && (
        <table className="table">
          <thead>
            <tr><th></th><th>Ime i prezime</th><th>Email</th><th>Uloga</th><th>Država</th><th>Pridružio se</th><th></th></tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id}>
                <td><Avatar user={u} size={32} /></td>
                <td>{u.firstName} {u.lastName}</td>
                <td>{u.email}</td>
                <td><span className={`badge badge-${u.role.toLowerCase()}`}>{ROLE_LABELS[u.role]}</span></td>
                <td>{u.country}</td>
                <td>{formatDate(u.createdAt)}</td>
                <td>
                  {u.role !== "ADMIN" && (
                    <button type="button" className="danger" disabled={deleting === u.id}
                            onClick={() => handleDelete(u)}>
                      Obriši
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
