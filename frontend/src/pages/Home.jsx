import { useEffect, useState } from "react";
import api from "../api/client";

export default function Home() {
  const [status, setStatus] = useState("provera...");

  useEffect(() => {
    api.get("/health")
      .then((res) => setStatus(res.data.status))
      .catch(() => setStatus("Engine nije dostupan"));
  }, []);

  return (
    <div className="page">
      <h1>Planinarske staze</h1>
      <p>Status Engine-a: {status}</p>
    </div>
  );
}
