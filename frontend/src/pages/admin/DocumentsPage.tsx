import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { adminApi } from "@/api/admin.api";
import { schemesApi } from "@/api/schemes.api";
import { DocumentTable } from "@/components/admin/DocumentTable";
import { PdfUploadDropzone } from "@/components/admin/PdfUploadDropzone";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export function DocumentsPage() {
  const queryClient = useQueryClient();
  const [schemeTitle, setSchemeTitle] = useState("");
  const [schemeMinistry, setSchemeMinistry] = useState("");
  const [schemeLevel, setSchemeLevel] = useState<"central" | "state">("central");
  const [schemeState, setSchemeState] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const schemesQuery = useQuery({
    queryKey: ["schemes"],
    queryFn: () => schemesApi.list(),
  });

  const docsQuery = useQuery({
    queryKey: ["admin-documents"],
    queryFn: () => adminApi.listDocuments(1),
    refetchInterval: (query) => {
      const hasActive = query.state.data?.items.some(
        (d) => d.status === "pending" || d.status === "processing"
      );
      return hasActive ? 3000 : false;
    },
  });

  const statusQuery = useQuery({
    queryKey: ["admin-embeddings-status"],
    queryFn: adminApi.getEmbeddingsStatus,
    refetchInterval: 5000,
  });

  const invalidateAll = () => {
    queryClient.invalidateQueries({ queryKey: ["schemes"] });
    queryClient.invalidateQueries({ queryKey: ["admin-documents"] });
    queryClient.invalidateQueries({ queryKey: ["admin-embeddings-status"] });
  };

  const createSchemeMutation = useMutation({
    mutationFn: () =>
      adminApi.createScheme({
        title: schemeTitle,
        ministry: schemeMinistry || null,
        level: schemeLevel,
        state: schemeLevel === "state" ? schemeState || null : null,
      }),
    onSuccess: () => {
      setSchemeTitle("");
      setSchemeMinistry("");
      setSchemeState("");
      setErrorMsg(null);
      invalidateAll();
    },
    onError: (err) => setErrorMsg(err instanceof Error ? err.message : "Failed to create scheme"),
  });

  const uploadMutation = useMutation({
    mutationFn: ({ schemeId, file }: { schemeId: string; file: File }) =>
      adminApi.uploadDocument(schemeId, file),
    onSuccess: () => {
      setErrorMsg(null);
      invalidateAll();
    },
    onError: (err) => setErrorMsg(err instanceof Error ? err.message : "Upload failed"),
  });

  const reindexMutation = useMutation({
    mutationFn: adminApi.reindexDocument,
    onSuccess: invalidateAll,
  });

  const deleteMutation = useMutation({
    mutationFn: adminApi.deleteDocument,
    onSuccess: invalidateAll,
  });

  const stats = statusQuery.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Document Management & Embeddings</h1>
        <p className="text-sm text-muted-foreground">
          Create schemes, upload official PDFs, and monitor Qdrant vector indexing.
        </p>
      </div>

      {errorMsg && <div className="rounded-md bg-red-50 p-3 text-sm text-destructive">{errorMsg}</div>}

      <div className="grid gap-4 sm:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Qdrant Vectors</CardTitle>
          </CardHeader>
          <CardContent className="text-2xl font-bold">{stats?.collection_points ?? 0}</CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Indexed Docs</CardTitle>
          </CardHeader>
          <CardContent className="text-2xl font-bold text-emerald-600">
            {stats?.indexed_docs ?? 0}
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Queue Depth</CardTitle>
          </CardHeader>
          <CardContent className="text-2xl font-bold text-blue-600">
            {stats?.queue_depth ?? 0}
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Failed Docs</CardTitle>
          </CardHeader>
          <CardContent className="text-2xl font-bold text-destructive">
            {stats?.failed_docs ?? 0}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>1. Create Scheme</CardTitle>
        </CardHeader>
        <CardContent>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              createSchemeMutation.mutate();
            }}
            className="grid gap-3 sm:grid-cols-4"
          >
            <Input
              placeholder="Scheme title (e.g., PM-KISAN)"
              required
              value={schemeTitle}
              onChange={(e) => setSchemeTitle(e.target.value)}
            />
            <Input
              placeholder="Ministry"
              value={schemeMinistry}
              onChange={(e) => setSchemeMinistry(e.target.value)}
            />
            <select
              value={schemeLevel}
              onChange={(e) => setSchemeLevel(e.target.value as "central" | "state")}
              className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
            >
              <option value="central">Central</option>
              <option value="state">State</option>
            </select>
            <div className="flex gap-2">
              {schemeLevel === "state" && (
                <Input
                  placeholder="State"
                  value={schemeState}
                  onChange={(e) => setSchemeState(e.target.value)}
                />
              )}
              <Button type="submit" disabled={createSchemeMutation.isPending}>
                Add Scheme
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>2. Upload Scheme PDF</CardTitle>
        </CardHeader>
        <CardContent>
          <PdfUploadDropzone
            schemes={schemesQuery.data?.items ?? []}
            isUploading={uploadMutation.isPending}
            onUpload={(schemeId, file) => uploadMutation.mutate({ schemeId, file })}
          />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>3. Ingestion Queue & Indexed Documents</CardTitle>
        </CardHeader>
        <CardContent>
          <DocumentTable
            documents={docsQuery.data?.items ?? []}
            onReindex={(id) => reindexMutation.mutate(id)}
            onDelete={(id) => deleteMutation.mutate(id)}
          />
        </CardContent>
      </Card>
    </div>
  );
}
