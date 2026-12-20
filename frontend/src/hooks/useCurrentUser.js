import { useEffect, useState } from "react";
import { TOKEN_KEY } from "../api/client";
import { getMe } from "../api/users";

// Prijavljeni korisnik (ili null). Treba stazama da znaju ko je autor i da li sme da pravi stazu.
// TODO (kad Daniel doda AuthContext): zameniti sa useAuth()
export default function useCurrentUser() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(() => !!localStorage.getItem(TOKEN_KEY));

  useEffect(() => {
    if (!localStorage.getItem(TOKEN_KEY)) return;
    getMe()
      .then(setUser)
      .catch(() => setUser(null))
      .finally(() => setLoading(false));
  }, []);

  return { user, loading };
}
