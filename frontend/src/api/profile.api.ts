import { apiFetch } from "@/api/client";
import type { ProfileUpdatePayload, UserProfile } from "@/types/api";

export const profileApi = {
  get: () => apiFetch<UserProfile>("/profile"),
  update: (payload: ProfileUpdatePayload) =>
    apiFetch<UserProfile>("/profile", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
};
