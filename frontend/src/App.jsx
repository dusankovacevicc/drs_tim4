import { BrowserRouter, Route, Routes } from "react-router-dom";
import Home from "./pages/Home";
import ProfilePage from "./pages/ProfilePage";
import TrailFormPage from "./pages/TrailFormPage";
import TrailListPage from "./pages/TrailListPage";
import TrailPage from "./pages/TrailPage";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/profil" element={<ProfilePage />} />
        <Route path="/staze" element={<TrailListPage />} />
        <Route path="/staze/nova" element={<TrailFormPage />} />
        <Route path="/staze/:id" element={<TrailPage />} />
        <Route path="/staze/:id/izmena" element={<TrailFormPage />} />
        {/* Svako dodaje svoje rute ovde */}
      </Routes>
    </BrowserRouter>
  );
}
