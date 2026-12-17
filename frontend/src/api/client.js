import axios from "axios";

// Svi pozivi ka Engine-u idu preko ovog klijenta: import api from "../api/client"
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:5000/api",
});

export default api;
