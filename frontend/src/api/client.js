import axios from "axios";

export const API_URL = import.meta.env.VITE_API_URL || "http://localhost:5000/api";

// Kljuc pod kojim se cuva JWT posle prijave (AuthContext ga upisuje/brise)
export const TOKEN_KEY = "accessToken";

// Svi pozivi ka Engine-u idu preko ovog klijenta: import api from "../api/client"
const api = axios.create({ baseURL: API_URL });

export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (token) => localStorage.setItem(TOKEN_KEY, token);
export const clearToken = () => localStorage.removeItem(TOKEN_KEY);

// AuthContext ovde prijavljuje sta da se radi kad sesija vise ne vazi
let unauthorizedHandler = null;
export const onUnauthorized = (handler) => {
  unauthorizedHandler = handler;
};

// Svakom zahtevu dodaje token, ako je korisnik prijavljen
api.interceptors.request.use((config) => {
  const token = getToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Sesija vise ne vazi (401 ili obrisan nalog preko WebSocket-a): obrisi token i javi AuthContext-u
export function handleUnauthorized(message) {
  clearToken();
  unauthorizedHandler?.(message);
}

// 401 = token istekao, opozvan (logout) ili nalog obrisan -> odjava i nazad na login.
// Izuzetak je sam login, gde 401 znaci "pogresna lozinka".
api.interceptors.response.use(
  (res) => res,
  (err) => {
    const isLogin = err.config?.url?.startsWith("/auth/login");
    if (err.response?.status === 401 && !isLogin && getToken()) {
      handleUnauthorized(err.response.data?.message);
    }
    return Promise.reject(err);
  }
);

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
