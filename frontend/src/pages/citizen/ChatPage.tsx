import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function ChatPage() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>AI Scheme Advisor Chat</CardTitle>
      </CardHeader>
      <CardContent className="text-sm text-muted-foreground">
        RAG Chat with Gemini 2.5 Pro, hybrid Qdrant search, and inline citations will be wired in Sprint 3.
      </CardContent>
    </Card>
  );
}
