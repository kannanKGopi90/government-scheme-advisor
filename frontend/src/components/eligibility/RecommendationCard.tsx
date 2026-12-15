import { CheckCircle2, AlertCircle, ExternalLink } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { EligibilityRecommendationItem } from "@/types/api";

interface RecommendationCardProps {
  item: EligibilityRecommendationItem;
}

export function RecommendationCard({ item }: RecommendationCardProps) {
  const pct = Math.round(item.match_score * 100);
  const badgeColor =
    pct >= 80
      ? "bg-emerald-100 text-emerald-800"
      : pct >= 50
        ? "bg-amber-100 text-amber-800"
        : "bg-slate-100 text-slate-700";

  return (
    <Card>
      <CardHeader className="flex flex-row items-start justify-between space-y-0 pb-3">
        <div>
          <CardTitle className="text-lg">{item.scheme.title}</CardTitle>
          <p className="mt-1 text-xs text-muted-foreground">
            {item.scheme.ministry ?? "Government of India"} • {item.scheme.level.toUpperCase()}
            {item.scheme.state ? ` (${item.scheme.state})` : ""}
          </p>
        </div>
        <span className={`rounded-full px-3 py-1 text-xs font-semibold ${badgeColor}`}>
          {pct}% Match
        </span>
      </CardHeader>

      <CardContent className="space-y-3 text-sm">
        {item.eligibility_reasons.length > 0 && (
          <div className="space-y-1">
            {item.eligibility_reasons.map((reason, idx) => (
              <div key={idx} className="flex items-start gap-2 text-emerald-700">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{reason}</span>
              </div>
            ))}
          </div>
        )}

        {item.missing_criteria.length > 0 && (
          <div className="space-y-1">
            {item.missing_criteria.map((gap, idx) => (
              <div key={idx} className="flex items-start gap-2 text-amber-700">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{gap}</span>
              </div>
            ))}
          </div>
        )}

        {item.scheme.official_url && (
          <a
            href={item.scheme.official_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
          >
            Official Portal <ExternalLink className="h-3 w-3" />
          </a>
        )}
      </CardContent>
    </Card>
  );
}
