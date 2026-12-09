import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function DocumentsPage() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Document Management & Embeddings</CardTitle>
      </CardHeader>
      <CardContent className="text-sm text-muted-foreground">
        PDF upload, OCR ingestion status, and Qdrant re-indexing controls will be wired in Sprint 2.
      </CardContent>
    </Card>
  );
}
