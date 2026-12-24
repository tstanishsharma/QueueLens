import { ArrowDownRight, ArrowUpRight, Minus, Info } from "lucide-react";
import { LineChart, Line, ResponsiveContainer } from "recharts";
import type { Metric, LoadState } from "@/lib/types";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Tip } from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";
export function KpiCard({
  metric,
  state,
}: {
  metric: Metric;
  state: LoadState;
}) {
  const Arrow =
    metric.change === 0
      ? Minus
      : (metric.change ?? 0) < 0
        ? ArrowDownRight
        : ArrowUpRight;
  return (
    <Card className="p-5" aria-busy={state === "loading"}>
      <div className="mb-4 flex items-center justify-between gap-2">
        <h2 className="font-medium text-muted">{metric.label}</h2>
        <Tip label={metric.note}>
          <button
            aria-label={`About ${metric.label}`}
            className="rounded text-muted hover:text-foreground"
          >
            <Info className="size-3.5" />
          </button>
        </Tip>
      </div>
      {state === "loading" ? (
        <>
          <Skeleton className="mb-4 h-9 w-28" />
          <Skeleton className="h-4 w-40" />
        </>
      ) : state === "error" ? (
        <>
          <div className="text-2xl font-semibold">—</div>
          <p className="mt-3 text-xs text-muted">
            Data unavailable · retry below
          </p>
        </>
      ) : (
        <>
          <div className="flex items-end justify-between gap-4">
            <p className="text-2xl font-semibold tracking-tight">
              {metric.value}
            </p>
            <div className="h-9 w-[84px] shrink-0" aria-hidden="true">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={metric.points.map((value) => ({ value }))}>
                  <Line
                    type="monotone"
                    dataKey="value"
                    stroke={
                      metric.tone === "warning"
                        ? "var(--warning)"
                        : metric.tone === "success"
                          ? "var(--success)"
                          : "var(--link)"
                    }
                    strokeWidth={1.8}
                    dot={false}
                    isAnimationActive={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div className="mt-3 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs">
            {metric.change !== null ? (
              <span
                className={cn(
                  "inline-flex items-center font-medium",
                  metric.change === 0
                    ? "text-muted"
                    : metric.good
                      ? "text-success"
                      : "text-warning",
                )}
              >
                <Arrow className="mr-0.5 size-3.5" />
                {metric.change > 0 ? "+" : ""}
                {metric.change.toFixed(1)}%
              </span>
            ) : null}
            <span className="text-muted">
              {metric.value === "—"
                ? "No cohorts in this period"
                : metric.changeLabel}
            </span>
          </div>
        </>
      )}
    </Card>
  );
}
