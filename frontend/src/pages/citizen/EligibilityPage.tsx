import { useMutation } from "@tanstack/react-query";
import { Sparkles } from "lucide-react";
import { eligibilityApi } from "@/api/eligibility.api";
import { RecommendationCard } from "@/components/eligibility/RecommendationCard";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

export function EligibilityPage() {
  const recommendMutation = useMutation({
    mutationFn: () => eligibilityApi.recommend(),
  });

  const recommendations = recommendMutation.data?.recommendations ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Scheme Eligibility Recommendations</h1>
          <p className="text-sm text-muted-foreground">
            Analyze your saved Citizen Profile against active Central & State schemes.
          </p>
        </div>
        <Button onClick={() => recommendMutation.mutate()} disabled={recommendMutation.isPending}>
          <Sparkles className="mr-2 h-4 w-4" />
          {recommendMutation.isPending ? "Analyzing Profile..." : "Check My Eligible Schemes"}
        </Button>
      </div>

      {recommendMutation.isError && (
        <p className="rounded bg-red-50 p-3 text-sm text-destructive">
          {recommendMutation.error instanceof Error
            ? recommendMutation.error.message
            : "Failed to evaluate eligibility."}
        </p>
      )}

      {recommendMutation.isIdle ? (
        <Card>
          <CardContent className="py-10 text-center text-sm text-muted-foreground">
            Click <strong>Check My Eligible Schemes</strong> to see schemes matched to your age,
            state, income, occupation, and category.
          </CardContent>
        </Card>
      ) : recommendations.length === 0 && !recommendMutation.isPending ? (
        <Card>
          <CardContent className="py-10 text-center text-sm text-muted-foreground">
            No active schemes found in the database yet.
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {recommendations.map((item) => (
            <RecommendationCard key={item.scheme.id} item={item} />
          ))}
        </div>
      )}
    </div>
  );
}
