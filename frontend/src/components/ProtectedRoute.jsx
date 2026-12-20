import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../context/useAuth";

/*
  Samo prijavljeni:            <Route element={<ProtectedRoute />}> ... </Route>
  Samo odredjene uloge:        <Route element={<ProtectedRoute roles={["ADMIN"]} />}> ... </Route>
*/
export default function ProtectedRoute({ roles }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) return <p className="page">Učitavanje...</p>;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  if (roles && !roles.includes(user.role)) {
    return (
      <div className="page">
        <h2>Nemate pristup</h2>
        <p>Ova stranica nije dostupna za vašu ulogu.</p>
      </div>
    );
  }
  return <Outlet />;
}

// Za stranice kao login/registracija: prijavljenog korisnika vrati tamo odakle je dosao
export function GuestRoute() {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <p className="page">Učitavanje...</p>;
  return user ? <Navigate to={location.state?.from || "/"} replace /> : <Outlet />;
}
