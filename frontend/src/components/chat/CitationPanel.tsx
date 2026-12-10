import { FileText, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { Citation } from "@/types/api";

interface CitationPanelProps {
  citations: Citation[];
  activeIndex: number | null;
  onClose: () => void;
}

export function CitationPanel({ citations, activeIndex, onClose }: CitationPanelProps) {
  if (citations.length === 0) return null;

  return (
    <aside className="flex h-full w-full flex-col rounded-lg border bg-white p-4 shadow-sm lg:w-80">
      <div className="mb-3 flex items-center justify-between border-b pb-2">
        <div className="flex items-center gap-2 font-semibold">
          <FileText className="h-4 w-4 text-primary" />
          <span>Official Citations ({citations.length})</span>
        </div>
        <Button variant="ghost" size="sm" onClick={onClose}>
          <X className="h-4 w-4" />
        </Button>
      </div>

      <div className="space-y-3 overflow-y-auto pr-1">
        {citations.map((c) => {
          const isHighlighted = activeIndex === c.index;
          return (
            <div
              key={`${c.index}-${c.chunk_id}`}
              className={`rounded-md border p-3 text-xs transition-colors ${
                isHighlighted ? "border-primary bg-blue-50/70" : "bg-slate-50"
              }`}
            >
              <div className="mb-1 flex items-center justify-between font-semibold text-slate-900">
                <span>
                  [{c.index}] {c.scheme_title ?? "Government Scheme"}
                </span>
                <span className="text-muted-foreground">p. {c.page_number}</span>
              </div>
              <p className="mb-1.5 truncate text-[11px] text-muted-foreground">
                {c.filename}
                {c.section_title ? ` • ${c.section_title}` : ""}
              </p>
              <p className="whitespace-pre-wrap leading-relaxed text-slate-700">{c.snippet}</p>
            </div>
          );
        })}
      </div>
    </aside>
  );
}
