import type { Citation } from "@/types/api";

interface MessageBubbleProps {
  role: "user" | "assistant" | "system";
  content: string;
  citations?: Citation[];
  onSelectCitation?: (citations: Citation[], index: number) => void;
}

export function MessageBubble({
  role,
  content,
  citations = [],
  onSelectCitation,
}: MessageBubbleProps) {
  const isUser = role === "user";

  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[85%] rounded-lg px-4 py-3 text-sm leading-relaxed ${
          isUser ? "bg-primary text-primary-foreground" : "border bg-white text-slate-800 shadow-sm"
        }`}
      >
        <div className="whitespace-pre-wrap">{content}</div>

        {!isUser && citations.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-1.5 border-t pt-2">
            {citations.map((c) => (
              <button
                key={`${c.index}-${c.chunk_id}`}
                type="button"
                onClick={() => onSelectCitation?.(citations, c.index)}
                className="rounded bg-blue-50 px-2 py-0.5 text-xs font-medium text-primary hover:bg-blue-100"
              >
                [{c.index}] {c.scheme_title ?? c.filename} (p.{c.page_number})
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
