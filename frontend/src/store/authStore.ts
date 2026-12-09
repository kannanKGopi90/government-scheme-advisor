import type { User } from "@/types/api";

interface AuthState {
  accessToken: string | null;
  user: User | null;
}

const state: AuthState = {
  accessToken: null,
  user: null,
};

const listeners = new Set<() => void>();

export const authStore = {
  getState: (): AuthState => state,
  setAuth: (accessToken: string, user: User) => {
    state.accessToken = accessToken;
    state.user = user;
    listeners.forEach((fn) => fn());
  },
  setAccessToken: (accessToken: string) => {
    state.accessToken = accessToken;
    listeners.forEach((fn) => fn());
  },
  clear: () => {
    state.accessToken = null;
    state.user = null;
    listeners.forEach((fn) => fn());
  },
  subscribe: (fn: () => void) => {
    listeners.add(fn);
    return () => {
      listeners.delete(fn);
    };
  },
};
