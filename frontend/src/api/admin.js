import api from "./client";

export const listUsers = (params = {}) => api.get("/admin/users", { params }).then((r) => r.data.users);

export const deleteUser = (id) => api.delete(`/admin/users/${id}`);

export const listRoleRequests = (status = "PENDING") =>
  api.get("/admin/role-requests", { params: { status } }).then((r) => r.data.requests);

export const approveRoleRequest = (id) =>
  api.post(`/admin/role-requests/${id}/approve`).then((r) => r.data.request);

export const rejectRoleRequest = (id, reason) =>
  api.post(`/admin/role-requests/${id}/reject`, { reason }).then((r) => r.data.request);
