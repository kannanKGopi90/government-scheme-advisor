import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { MessageSquarePlus, Send } from "lucide-react";
import { chatApi } from "@/api/chat.api";
import { CitationPanel } from "@/components/chat/CitationPanel";
import { MessageBubble } from "@/components/chat/MessageBubble";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useChatStream } from "@/hooks/useChatStream";
import type { Citation } from "@/types/api";

const STAGE_LABELS: Record<string, string> = {
  connecting: "Connecting...",
  expanding_query: "Understanding query...",
  searching: "Searching official scheme documents...",
  reranking: "Ranking most relevant guidelines...",
  generating: "Drafting grounded answer...",
};

export function ChatPage() {
  const queryClient = useQueryClient();
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [useProfileFilters, setUseProfileFilters] = useState(true);
  const [drawerCitations, setDrawerCitations] = useState<Citation[]>([]);
  const [activeCitationIdx, setActiveCitationIdx] = useState<number | null>(null);

  const sessionsQuery = useQuery({
    queryKey: ["chat-sessions"],
    queryFn: chatApi.listSessions,
  });

  useEffect(() => {
    if (!activeSessionId && sessionsQuery.data && sessionsQuery.data.length > 0) {
      setActiveSessionId(sessionsQuery.data[0].id);
    }
  }, [activeSessionId, sessionsQuery.data]);

  const messagesQuery = useQuery({
    queryKey: ["chat-messages", activeSessionId],
    queryFn: () => chatApi.getMessages(activeSessionId!),
    enabled: Boolean(activeSessionId),
  });

  const createSessionMutation = useMutation({
    mutationFn: () => chatApi.createSession(),
    onSuccess: (created) => {
      queryClient.invalidateQueries({ queryKey: ["chat-sessions"] });
      setActiveSessionId(created.id);
      setDrawerCitations([]);
    },
  });

  const { sendMessage, isStreaming, stage, streamingContent, streamingCitations, error } =
    useChatStream(activeSessionId);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isStreaming) return;

    let targetSessionId = activeSessionId;
    if (!targetSessionId) {
      const created = await createSessionMutation.mutateAsync();
      targetSessionId = created.id;
    }

    const question = input;
    setInput("");
    await sendMessage(question, useProfileFilters, targetSessionId);
  };

  return (
    <div className="flex h-[calc(100vh-8rem)] flex-col gap-4 lg:flex-row">
      {/* Sessions Sidebar */}
      <Card className="flex w-full flex-col p-3 lg:w-64">
        <Button
          onClick={() => createSessionMutation.mutate()}
          disabled={createSessionMutation.isPending}
          className="mb-3 w-full"
        >
          <MessageSquarePlus className="mr-2 h-4 w-4" />
          New Chat
        </Button>

        <div className="flex-1 space-y-1 overflow-y-auto">
          {(sessionsQuery.data ?? []).map((s) => (
            <button
              key={s.id}
              type="button"
              onClick={() => {
                setActiveSessionId(s.id);
                setDrawerCitations([]);
              }}
              className={`w-full truncate rounded-md px-3 py-2 text-left text-sm transition-colors ${
                s.id === activeSessionId
                  ? "bg-primary/10 font-medium text-primary"
                  : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              {s.title}
            </button>
          ))}
        </div>
      </Card>

      {/* Main Chat Area */}
      <Card className="flex flex-1 flex-col overflow-hidden p-4">
        <div className="mb-3 flex items-center justify-between border-b pb-2">
          <div>
            <h2 className="font-semibold">AI Government Scheme Advisor</h2>
            <p className="text-xs text-muted-foreground">
              Grounded answers from indexed Central & State scheme PDFs
            </p>
          </div>
          <label className="flex items-center gap-2 text-xs text-slate-600">
            <input
              type="checkbox"
              checked={useProfileFilters}
              onChange={(e) => setUseProfileFilters(e.target.checked)}
            />
            Filter by my Eligibility Profile
          </label>
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto pr-2">
          {(messagesQuery.data ?? []).map((m) => (
            <MessageBubble
              key={m.id}
              role={m.role}
              content={m.content}
              citations={m.citations}
              onSelectCitation={(cites, idx) => {
                setDrawerCitations(cites);
                setActiveCitationIdx(idx);
              }}
            />
          ))}

          {isStreaming && (
            <MessageBubble
              role="assistant"
              content={streamingContent || (stage ? STAGE_LABELS[stage] ?? stage : "Thinking...")}
              citations={streamingCitations}
              onSelectCitation={(cites, idx) => {
                setDrawerCitations(cites);
                setActiveCitationIdx(idx);
              }}
            />
          )}

          {error && <p className="rounded bg-red-50 p-2 text-xs text-destructive">{error}</p>}
        </div>

        <form onSubmit={handleSend} className="mt-3 flex gap-2 border-t pt-3">
          <Input
            placeholder="Ask about PM-KISAN, scholarships, housing subsidies, or eligibility..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={isStreaming}
          />
          <Button type="submit" disabled={isStreaming || !input.trim()}>
            <Send className="h-4 w-4" />
          </Button>
        </form>
      </Card>

      {/* Interactive Citation Drawer */}
      <CitationPanel
        citations={drawerCitations}
        activeIndex={activeCitationIdx}
        onClose={() => setDrawerCitations([])}
      />
    </div>
  );
}
