import { apiFetch } from "@/api/client";
import type { SchemeListResponse } from "@/types/api";

export const schemesApi = {
  list: (params: { state?: string; category?: string; q?: string; page?: number } = {}) => {
    const query = new URLSearchParams();
    if (params.state) query.set("state", params.state);
    if (params.category) query.set("category", params.category);
    if (params.q) query.set("q", params.q);
    if (params.page) query.set("page", String(params.page));
    const qs = query.toString();
    return apiFetch<SchemeListResponse>(`/schemes${qs ? `?${qs}` : ""}`);
  },
};
