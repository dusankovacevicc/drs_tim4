import { BrowserRouter, Route, Routes } from "react-router-dom";
import Home from "./pages/Home";
import ProfilePage from "./pages/ProfilePage";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/profil" element={<ProfilePage />} />
        {/* Svako dodaje svoje rute ovde */}
      </Routes>
    </BrowserRouter>
  );
}
