import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { streamPostSse } from "@/services/sseService";
import { authStore } from "@/store/authStore";
import type { Citation } from "@/types/api";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";

export function useChatStream(sessionId: string | null) {
  const queryClient = useQueryClient();
  const [isStreaming, setIsStreaming] = useState(false);
  const [stage, setStage] = useState<string | null>(null);
  const [streamingContent, setStreamingContent] = useState("");
  const [streamingCitations, setStreamingCitations] = useState<Citation[]>([]);
  const [error, setError] = useState<string | null>(null);

  const sendMessage = async (
    content: string,
    useProfileFilters: boolean,
    overrideSessionId?: string
  ) => {
    const targetId = overrideSessionId ?? sessionId;
    if (!targetId || !content.trim()) return;
    const { accessToken } = authStore.getState();
    if (!accessToken) {
      setError("Authentication required.");
      return;
    }

    setIsStreaming(true);
    setError(null);
    setStage("connecting");
    setStreamingContent("");
    setStreamingCitations([]);

    try {
      await streamPostSse(
        `${API_BASE}/chat/sessions/${targetId}/messages`,
        { content, use_profile_filters: useProfileFilters },
        accessToken,
        (event, rawData) => {
          const parsed = JSON.parse(rawData);
          if (event === "status") {
            setStage(parsed.stage ?? null);
          } else if (event === "token") {
            setStreamingContent((prev) => prev + (parsed.delta ?? ""));
          } else if (event === "citations") {
            setStreamingCitations(parsed.citations ?? []);
          } else if (event === "done") {
            setStage(null);
          }
        }
      );
      await queryClient.invalidateQueries({ queryKey: ["chat-messages", targetId] });
      await queryClient.invalidateQueries({ queryKey: ["chat-sessions"] });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to stream response");
    } finally {
      setIsStreaming(false);
      setStage(null);
      setStreamingContent("");
    }
  };

  return {
    sendMessage,
    isStreaming,
    stage,
    streamingContent,
    streamingCitations,
    error,
  };
}
