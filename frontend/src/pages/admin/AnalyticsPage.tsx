import { useQuery } from "@tanstack/react-query";
import { analyticsApi } from "@/api/analytics.api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function AnalyticsPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["admin-analytics", 30],
    queryFn: () => analyticsApi.overview(30),
  });

  if (isLoading) {
    return <p className="text-sm text-muted-foreground">Loading analytics...</p>;
  }

  if (error || !data) {
    return (
      <p className="rounded bg-red-50 p-3 text-sm text-destructive">
        Failed to load analytics overview.
      </p>
    );
  }

  const maxDaily = Math.max(1, ...data.daily_chats.map((d) => d.count));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Platform Analytics (Last {data.days} Days)</h1>
        <p className="text-sm text-muted-foreground">
          Monitor citizen RAG chat volume, eligibility checks, search latency, and popular schemes.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Total RAG Chats</CardTitle>
          </CardHeader>
          <CardContent className="text-3xl font-bold">{data.total_chats}</CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Eligibility Checks
            </CardTitle>
          </CardHeader>
          <CardContent className="text-3xl font-bold text-primary">
            {data.total_eligibility_checks}
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Avg RAG Latency
            </CardTitle>
          </CardHeader>
          <CardContent className="text-3xl font-bold">{data.avg_search_latency_ms} ms</CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Daily Chat Usage</CardTitle>
          </CardHeader>
          <CardContent>
            {data.daily_chats.length === 0 ? (
              <p className="text-sm text-muted-foreground">No chat queries recorded yet.</p>
            ) : (
              <div className="space-y-2">
                {data.daily_chats.map((d) => (
                  <div key={d.date} className="flex items-center gap-3 text-xs">
                    <span className="w-24 text-muted-foreground">{d.date}</span>
                    <div className="h-3 flex-1 rounded bg-slate-100">
                      <div
                        className="h-3 rounded bg-primary"
                        style={{ width: `${Math.round((d.count / maxDaily) * 100)}%` }}
                      />
                    </div>
                    <span className="w-8 text-right font-medium">{d.count}</span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Popular Schemes</CardTitle>
          </CardHeader>
          <CardContent>
            {data.popular_schemes.length === 0 ? (
              <p className="text-sm text-muted-foreground">No scheme interactions recorded yet.</p>
            ) : (
              <ul className="divide-y text-sm">
                {data.popular_schemes.map((s) => (
                  <li key={s.scheme_id} className="flex items-center justify-between py-2">
                    <span className="font-medium">{s.title}</span>
                    <span className="text-xs text-muted-foreground">{s.interactions} hits</span>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
