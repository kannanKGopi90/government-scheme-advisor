import { useState } from "react";
import { Upload } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { Scheme } from "@/types/api";

interface PdfUploadDropzoneProps {
  schemes: Scheme[];
  isUploading: boolean;
  onUpload: (schemeId: string, file: File) => void;
}

export function PdfUploadDropzone({ schemes, isUploading, onUpload }: PdfUploadDropzoneProps) {
  const [selectedSchemeId, setSelectedSchemeId] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSchemeId || !selectedFile) return;
    onUpload(selectedSchemeId, selectedFile);
    setSelectedFile(null);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-1">
          <label className="text-sm font-medium">Target Government Scheme</label>
          <select
            required
            value={selectedSchemeId}
            onChange={(e) => setSelectedSchemeId(e.target.value)}
            className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
          >
            <option value="">Select a scheme...</option>
            {schemes.map((s) => (
              <option key={s.id} value={s.id}>
                {s.title} ({s.level.toUpperCase()})
              </option>
            ))}
          </select>
        </div>

        <div className="space-y-1">
          <label className="text-sm font-medium">Scheme Guidelines PDF</label>
          <input
            type="file"
            accept="application/pdf,.pdf"
            required
            onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
            className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm file:mr-3 file:border-0 file:bg-transparent file:text-sm file:font-medium"
          />
        </div>
      </div>

      <Button type="submit" disabled={isUploading || !selectedSchemeId || !selectedFile}>
        <Upload className="mr-2 h-4 w-4" />
        {isUploading ? "Uploading & Queuing..." : "Upload PDF for Indexing"}
      </Button>
    </form>
  );
}
