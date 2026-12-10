import { apiFetch } from "@/api/client";
import type { ChatMessage, ChatSession } from "@/types/api";

export const chatApi = {
  listSessions: () => apiFetch<ChatSession[]>("/chat/sessions"),

  createSession: (title?: string) =>
    apiFetch<ChatSession>("/chat/sessions", {
      method: "POST",
      body: JSON.stringify({ title }),
    }),

  getMessages: (sessionId: string) =>
    apiFetch<ChatMessage[]>(`/chat/sessions/${sessionId}/messages`),
};
