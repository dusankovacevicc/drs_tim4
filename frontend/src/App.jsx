import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar";
import ProtectedRoute, { GuestRoute } from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import AdminRequestsPage from "./pages/admin/AdminRequestsPage";
import AdminUsersPage from "./pages/admin/AdminUsersPage";
import FavoritesPage from "./pages/FavoritesPage";
import Home from "./pages/Home";
import Login from "./pages/Login";
import ProfilePage from "./pages/ProfilePage";
import Register from "./pages/Register";
import TrailFormPage from "./pages/TrailFormPage";
import TrailListPage from "./pages/TrailListPage";
import TrailPage from "./pages/TrailPage";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Navbar />
        <Routes>
          <Route path="/" element={<Home />} />

          {/* Staze: lista i stranica staze su javne */}
          <Route path="/staze" element={<TrailListPage />} />
          <Route path="/staze/:id" element={<TrailPage />} />

          {/* Samo za neprijavljene */}
          <Route element={<GuestRoute />}>
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
          </Route>

          {/* Samo prijavljeni (bilo koja uloga) */}
          <Route element={<ProtectedRoute />}>
            <Route path="/profil" element={<ProfilePage />} />
            <Route path="/omiljene" element={<FavoritesPage />} />
          </Route>

          {/* Samo autor: nova staza i izmena (da je to bas njegova staza proverava TrailFormPage) */}
          <Route element={<ProtectedRoute roles={["AUTOR"]} />}>
            <Route path="/staze/nova" element={<TrailFormPage />} />
            <Route path="/staze/:id/izmena" element={<TrailFormPage />} />
          </Route>

          {/* Samo admin: zahtevi za ulogu autora i korisnici */}
          <Route element={<ProtectedRoute roles={["ADMIN"]} />}>
            <Route path="/admin" element={<Navigate to="/admin/zahtevi" replace />} />
            <Route path="/admin/zahtevi" element={<AdminRequestsPage />} />
            <Route path="/admin/korisnici" element={<AdminUsersPage />} />
          </Route>

          <Route path="*" element={<div className="page"><h2>Stranica ne postoji</h2></div>} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
