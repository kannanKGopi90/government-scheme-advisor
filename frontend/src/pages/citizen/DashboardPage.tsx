import { useQuery } from "@tanstack/react-query";
import { schemesApi } from "@/api/schemes.api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function DashboardPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["schemes"],
    queryFn: () => schemesApi.list(),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Discover Indian Government Schemes</h1>
        <p className="text-muted-foreground">
          Browse Central & State welfare schemes or ask the AI Advisor for personalized eligibility.
        </p>
      </div>

      {isLoading ? (
        <p className="text-sm text-muted-foreground">Loading schemes...</p>
      ) : data && data.items.length > 0 ? (
        <div className="grid gap-4 md:grid-cols-2">
          {data.items.map((scheme) => (
            <Card key={scheme.id}>
              <CardHeader>
                <CardTitle>{scheme.title}</CardTitle>
              </CardHeader>
              <CardContent className="text-sm text-muted-foreground">
                <p>Ministry: {scheme.ministry ?? "N/A"}</p>
                <p>Level: {scheme.level.toUpperCase()}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <Card>
          <CardContent className="py-8 text-center text-sm text-muted-foreground">
            No schemes indexed yet. Complete your Eligibility Profile or upload PDFs in Admin.
          </CardContent>
        </Card>
      )}
    </div>
  );
}
