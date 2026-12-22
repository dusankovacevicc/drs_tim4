import { Link, NavLink } from "react-router-dom";
import { useAuth } from "../context/useAuth";
import { ROLE_LABELS } from "../utils/format";
import Avatar from "./Avatar";

export default function Navbar() {
  const { user, logout } = useAuth();

  return (
    <header className="navbar">
      <Link to="/" className="brand">⛰ Planinarske staze</Link>
      <nav>
        <NavLink to="/" end>Početna</NavLink>
        <NavLink to="/staze">Staze</NavLink>
        {user && <NavLink to="/omiljene">Omiljene</NavLink>}
        {/* Ostali dodaju svoje linkove ovde */}
        {user?.role === "ADMIN" && <NavLink to="/admin">Admin</NavLink>}
      </nav>
      <div className="navbar-user">
        {user ? (
          <>
            <NavLink to="/profil" className="navbar-profile" title="Moj profil">
              <Avatar user={user} size={28} />
              <span>{user.firstName} {user.lastName}</span>
              <span className={`badge badge-${user.role.toLowerCase()}`}>{ROLE_LABELS[user.role]}</span>
            </NavLink>
            <button type="button" className="btn-link" onClick={logout}>Odjava</button>
          </>
        ) : (
          <>
            <NavLink to="/login">Prijava</NavLink>
            <NavLink to="/register" className="btn-small">Registracija</NavLink>
          </>
        )}
      </div>
    </header>
  );
}
