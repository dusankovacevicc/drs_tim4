import axios from "axios";

export const API_URL = import.meta.env.VITE_API_URL || "http://localhost:5000/api";

// Kljuc pod kojim se cuva JWT posle prijave (AuthContext ga upisuje/brise)
export const TOKEN_KEY = "accessToken";

// Svi pozivi ka Engine-u idu preko ovog klijenta: import api from "../api/client"
const api = axios.create({ baseURL: API_URL });

// Svakom zahtevu dodaje token, ako je korisnik prijavljen
api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Slike sa Engine-a dolaze kao "/api/uploads/..."; ovo pravi pun URL za <img src>
export function mediaUrl(path) {
  if (!path) return null;
  if (/^https?:\/\//.test(path)) return path;
  return new URL(API_URL).origin + path;
}

// Poruka greske iz odgovora Engine-a (ili opsta, ako server nije odgovorio)
export function errorMessage(err, fallback = "Doslo je do greske. Pokusajte ponovo.") {
  return err?.response?.data?.message || fallback;
}

export default api;
