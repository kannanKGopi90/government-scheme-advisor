import { apiFetch } from "@/api/client";
import type { EligibilityRecommendResponse, ProfileUpdatePayload } from "@/types/api";

export const eligibilityApi = {
  recommend: (overrideProfile?: ProfileUpdatePayload) =>
    apiFetch<EligibilityRecommendResponse>("/eligibility/recommend", {
      method: "POST",
      body: JSON.stringify({ override_profile: overrideProfile ?? null }),
    }),
};
