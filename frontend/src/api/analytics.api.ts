import { apiFetch } from "@/api/client";
import type { AnalyticsOverview } from "@/types/api";

export const analyticsApi = {
  overview: (days = 30) => apiFetch<AnalyticsOverview>(`/analytics/overview?days=${days}`),
};
