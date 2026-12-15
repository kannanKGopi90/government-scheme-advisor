import { RefreshCw, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { DocumentItem, DocumentStatus } from "@/types/api";

interface DocumentTableProps {
  documents: DocumentItem[];
  onReindex: (id: string) => void;
  onDelete: (id: string) => void;
}

const STATUS_BADGE: Record<DocumentStatus, string> = {
  pending: "bg-amber-100 text-amber-800",
  processing: "bg-blue-100 text-blue-800",
  indexed: "bg-emerald-100 text-emerald-800",
  failed: "bg-red-100 text-red-800",
};

export function DocumentTable({ documents, onReindex, onDelete }: DocumentTableProps) {
  if (documents.length === 0) {
    return (
      <p className="py-6 text-center text-sm text-muted-foreground">
        No PDF documents uploaded yet.
      </p>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="border-b text-xs uppercase text-muted-foreground">
          <tr>
            <th className="py-3 pr-4">Filename</th>
            <th className="py-3 pr-4">Status</th>
            <th className="py-3 pr-4">Pages</th>
            <th className="py-3 pr-4">Chunks</th>
            <th className="py-3 pr-4">Size</th>
            <th className="py-3 text-right">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y">
          {documents.map((doc) => (
            <tr key={doc.id}>
              <td className="py-3 pr-4 font-medium">
                <div>{doc.filename}</div>
                {doc.error_message && (
                  <div className="mt-1 text-xs text-destructive">{doc.error_message}</div>
                )}
              </td>
              <td className="py-3 pr-4">
                <span
                  className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${STATUS_BADGE[doc.status]}`}
                >
                  {doc.status}
                </span>
              </td>
              <td className="py-3 pr-4">{doc.page_count ?? "—"}</td>
              <td className="py-3 pr-4">{doc.chunk_count}</td>
              <td className="py-3 pr-4">{(doc.file_size_bytes / 1024).toFixed(1)} KB</td>
              <td className="py-3 text-right">
                <div className="inline-flex gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => onReindex(doc.id)}
                    title="Re-index document"
                  >
                    <RefreshCw className="h-3.5 w-3.5" />
                  </Button>
                  <Button
                    variant="destructive"
                    size="sm"
                    onClick={() => onDelete(doc.id)}
                    title="Delete document"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
