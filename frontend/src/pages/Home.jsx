import { useEffect, useState } from "react";
import api from "../api/client";
import { useAuth } from "../context/useAuth";

export default function Home() {
  const { user } = useAuth();
  const [status, setStatus] = useState("provera...");

  useEffect(() => {
    api.get("/health")
      .then((res) => setStatus(res.data.status))
      .catch(() => setStatus("Engine nije dostupan"));
  }, []);

  return (
    <div className="page">
      <h1>{user ? `Zdravo, ${user.firstName}!` : "Planinarske staze"}</h1>
      <p className="muted">Status Engine-a: {status}</p>
    </div>
  );
}
