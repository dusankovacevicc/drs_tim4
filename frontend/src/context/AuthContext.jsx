import { startTransition, useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { fetchMe, loginUser, logoutUser } from "../api/auth";
import { clearToken, getToken, onUnauthorized, setToken } from "../api/client";
import { connectSocket, disconnectSocket } from "../realtime/socket";
import { AuthContext } from "./useAuth";

export function AuthProvider({ children }) {
  const navigate = useNavigate();
  const [user, setUser] = useState(null);
  // dok proveravamo token sa servera, ne znamo da li je korisnik prijavljen
  const [loading, setLoading] = useState(() => Boolean(getToken()));

  // Pri ucitavanju stranice: token iz localStorage -> /me (uloga uvek sveza iz baze)
  useEffect(() => {
    if (!getToken()) return;
    fetchMe()
      .then((res) => setUser(res.data.user))
      .catch(() => clearToken())
      .finally(() => setLoading(false));
  }, []);

  // WebSocket konekcija prati prijavljenog korisnika (Igor): otvara se posle prijave, zatvara pri odjavi
  const userId = user?.id;
  useEffect(() => {
    if (userId) connectSocket();
    else disconnectSocket();
  }, [userId]);

  // Token istekao, opozvan ili nalog obrisan -> nazad na login
  useEffect(() => {
    onUnauthorized((message) => {
      navigate("/login", { replace: true, state: { message } });
      // u istom transition-u kao navigacija: inace ProtectedRoute preusmeri na login bez poruke
      startTransition(() => setUser(null));
    });
    return () => onUnauthorized(null);
  }, [navigate]);

  const login = async (email, password) => {
    const res = await loginUser(email, password);
    setToken(res.data.accessToken);
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = async () => {
    try {
      await logoutUser(); // token ide na crnu listu u Redis-u
    } catch {
      // i ako server ne odgovori, lokalno odjavljujemo
    } finally {
      clearToken();
      setUser(null);
      navigate("/login", { replace: true });
    }
  };

  // Npr. posle izmene profila (Igor): ponovo ucitaj korisnika sa servera
  const refreshUser = useCallback(async () => {
    const res = await fetchMe();
    setUser(res.data.user);
    return res.data.user;
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, refreshUser, setUser }}>
      {children}
    </AuthContext.Provider>
  );
}
