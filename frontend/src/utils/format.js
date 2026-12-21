export const ROLE_LABELS = { PLANINAR: "Planinar", AUTOR: "Autor", ADMIN: "Administrator" };

export function formatDate(iso) {
  if (!iso) return "";
  return new Date(iso).toLocaleDateString("sr-Latn-RS");
}

export function formatDateTime(iso) {
  if (!iso) return "";
  return new Date(iso).toLocaleString("sr-Latn-RS", { dateStyle: "short", timeStyle: "short" });
}
