import api from "./client";

// params: { q, mountain, difficulty, trailType, authorId, page, perPage }
export const listTrails = (params) => api.get("/trails", { params }).then((r) => r.data);

export const listMountains = () => api.get("/trails/mountains").then((r) => r.data.mountains);

export const getTrail = (id) => api.get(`/trails/${id}`).then((r) => r.data.trail);

export const createTrail = (data) => api.post("/trails", data).then((r) => r.data.trail);

export const updateTrail = (id, data) => api.put(`/trails/${id}`, data).then((r) => r.data.trail);

export const deleteTrail = (id) => api.delete(`/trails/${id}`);

export function uploadTrailImage(id, file) {
  const form = new FormData();
  form.append("image", file);
  return api.post(`/trails/${id}/image`, form).then((r) => r.data.trail);
}

export const deleteTrailImage = (id) => api.delete(`/trails/${id}/image`).then((r) => r.data.trail);
