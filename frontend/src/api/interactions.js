import api from "./client";

// Ocene: { average, count, mine }
export const getRating = (trailId) => api.get(`/trails/${trailId}/rating`).then((r) => r.data.rating);
export const rateTrail = (trailId, value) =>
  api.put(`/trails/${trailId}/rating`, { value }).then((r) => r.data.rating);
export const deleteRating = (trailId) => api.delete(`/trails/${trailId}/rating`).then((r) => r.data.rating);

// Omiljene: { count, isFavorite }
export const getFavorite = (trailId) => api.get(`/trails/${trailId}/favorite`).then((r) => r.data.favorite);
export const addFavorite = (trailId) => api.put(`/trails/${trailId}/favorite`).then((r) => r.data.favorite);
export const removeFavorite = (trailId) =>
  api.delete(`/trails/${trailId}/favorite`).then((r) => r.data.favorite);
// { trails, total, page, pages }
export const listMyFavorites = (params) => api.get("/trails/favorites", { params }).then((r) => r.data);

// Komentari: { comments, total, page, pages }
export const listComments = (trailId, params) =>
  api.get(`/trails/${trailId}/comments`, { params }).then((r) => r.data);

export function addComment(trailId, { title, text, image }) {
  const form = new FormData();
  form.append("title", title);
  form.append("text", text);
  if (image) form.append("image", image);
  return api.post(`/trails/${trailId}/comments`, form).then((r) => r.data.comment);
}

export const deleteComment = (trailId, commentId) => api.delete(`/trails/${trailId}/comments/${commentId}`);
