import api from "./client";

export const getMe = () => api.get("/auth/me").then((r) => r.data.user);

export const updateProfile = (data) => api.put("/users/me", data).then((r) => r.data.user);

export function uploadProfileImage(file) {
  const form = new FormData();
  form.append("image", file);
  return api.post("/users/me/image", form).then((r) => r.data.user);
}

export const deleteProfileImage = () => api.delete("/users/me/image").then((r) => r.data.user);

export const getMyRoleRequest = () => api.get("/users/me/role-request").then((r) => r.data.request);

export const sendRoleRequest = (message) =>
  api.post("/users/me/role-request", { message }).then((r) => r.data.request);
