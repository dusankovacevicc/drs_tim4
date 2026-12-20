import api from "./client";

export const registerUser = (data) => api.post("/auth/register", data);
export const loginUser = (email, password) => api.post("/auth/login", { email, password });
export const logoutUser = () => api.post("/auth/logout");
export const fetchMe = () => api.get("/auth/me");
