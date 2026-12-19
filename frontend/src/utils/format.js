export const ROLE_LABELS = { PLANINAR: "Planinar", AUTOR: "Autor", ADMIN: "Administrator" };

export function formatDate(iso) {
  if (!iso) return "";
  return new Date(iso).toLocaleDateString("sr-Latn-RS");
}
