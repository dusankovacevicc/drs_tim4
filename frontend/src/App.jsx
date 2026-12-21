import { BrowserRouter, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar";
import ProtectedRoute, { GuestRoute } from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import Home from "./pages/Home";
import Login from "./pages/Login";
import ProfilePage from "./pages/ProfilePage";
import Register from "./pages/Register";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Navbar />
        <Routes>
          <Route path="/" element={<Home />} />

          {/* Samo za neprijavljene */}
          <Route element={<GuestRoute />}>
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
          </Route>

          {/* Samo prijavljeni (bilo koja uloga) */}
          <Route element={<ProtectedRoute />}>
            <Route path="/profil" element={<ProfilePage />} />
          </Route>

          {/* Samo admin: ovde ide admin panel (lista korisnika, zahtevi za autora) */}
          <Route element={<ProtectedRoute roles={["ADMIN"]} />}>
            <Route path="/admin" element={<div className="page"><h1>Admin panel</h1></div>} />
          </Route>

          <Route path="*" element={<div className="page"><h2>Stranica ne postoji</h2></div>} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
