import { useSyncExternalStore } from "react";
import { authStore } from "@/store/authStore";

export function useAuth() {
  const snapshot = useSyncExternalStore(authStore.subscribe, authStore.getState);
  return {
    user: snapshot.user,
    accessToken: snapshot.accessToken,
    isAuthenticated: Boolean(snapshot.accessToken && snapshot.user),
    isAdmin: snapshot.user?.role === "admin",
  };
}
