import { NavLink } from "react-router-dom";

// Podmeni admin panela
export default function AdminNav() {
  return (
    <nav className="row admin-nav">
      <NavLink to="/admin/zahtevi">Zahtevi za autora</NavLink>
      <NavLink to="/admin/korisnici">Korisnici</NavLink>
    </nav>
  );
}
