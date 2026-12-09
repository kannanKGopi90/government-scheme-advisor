import { apiFetch } from "@/api/client";
import type {
  DocumentItem,
  DocumentListResponse,
  EmbeddingsStatus,
  Scheme,
  SchemeCreatePayload,
} from "@/types/api";

export const adminApi = {
  createScheme: (payload: SchemeCreatePayload) =>
    apiFetch<Scheme>("/admin/schemes", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listDocuments: (page = 1) => apiFetch<DocumentListResponse>(`/admin/documents?page=${page}`),

  uploadDocument: (schemeId: string, file: File) => {
    const formData = new FormData();
    formData.append("scheme_id", schemeId);
    formData.append("file", file);
    return apiFetch<DocumentItem>("/admin/documents/upload", {
      method: "POST",
      body: formData,
    });
  },

  reindexDocument: (documentId: string) =>
    apiFetch<DocumentItem>(`/admin/documents/${documentId}/reindex`, {
      method: "POST",
    }),

  deleteDocument: (documentId: string) =>
    apiFetch<void>(`/admin/documents/${documentId}`, {
      method: "DELETE",
    }),

  getEmbeddingsStatus: () => apiFetch<EmbeddingsStatus>("/admin/embeddings/status"),
};
