import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from "recharts";
import { ChevronRight } from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import type { Cohort, CohortStatus, LoadState } from "@/lib/types";
import { statusMeta } from "./status";
import { SectionSkeleton, StatePanel } from "./states";
export function Breakdown({
  cohorts,
  state,
  error,
  retry,
  onSelect,
  clear,
}: {
  cohorts: Cohort[];
  state: LoadState;
  error: string;
  retry: () => void;
  onSelect: (s: CohortStatus) => void;
  clear: () => void;
}) {
  const categories = (Object.keys(statusMeta) as CohortStatus[])
    .map((status) => ({
      status,
      ...statusMeta[status],
      count: cohorts.filter((c) => c.status === status).length,
    }))
    .filter((x) => x.count);
  return (
    <Card
      className="flex min-h-[408px] flex-col"
      aria-busy={state === "loading"}
    >
      <CardHeader>
        <div>
          <CardTitle>Decision breakdown</CardTitle>
          <p className="mt-1 text-xs text-muted">Where the evidence stands</p>
        </div>
      </CardHeader>
      {state === "loading" ? (
        <SectionSkeleton chart />
      ) : state === "error" ? (
        <StatePanel
          kind="error"
          title="Breakdown unavailable"
          description={error}
          onAction={retry}
        />
      ) : !cohorts.length ? (
        <StatePanel
          kind="empty"
          title="No cohorts to classify"
          description="Saved cohorts will appear here when they fall within your date range."
          onAction={clear}
          action="Reset date range"
        />
      ) : (
        <>
          <div
            className="relative mx-auto h-40 w-full max-w-[230px]"
            role="img"
            aria-label={categories
              .map((c) => `${c.count} ${c.label}`)
              .join(", ")}
          >
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={categories}
                  dataKey="count"
                  nameKey="label"
                  cx="50%"
                  cy="50%"
                  innerRadius={57}
                  outerRadius={73}
                  startAngle={90}
                  endAngle={-270}
                  paddingAngle={3}
                  stroke="var(--card)"
                  strokeWidth={2}
                  isAnimationActive={false}
                >
                  {categories.map((c) => (
                    <Cell
                      key={c.status}
                      fill={c.chart}
                      aria-label={`${c.label}: ${c.count} cohorts`}
                    />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    background: "var(--card)",
                    border: "1px solid var(--border)",
                    borderRadius: 8,
                    fontSize: 12,
                    color: "var(--foreground)",
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
            <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-2xl font-semibold">{cohorts.length}</span>
              <span className="text-xs text-muted">cohorts</span>
            </div>
          </div>
          <CardContent className="mt-2 flex-1 space-y-0.5 pb-4">
            {categories.map((c) => {
              const Icon = c.icon;
              return (
                <button
                  key={c.status}
                  onClick={() => onSelect(c.status)}
                  className="group flex w-full items-center justify-between gap-2 rounded-lg px-1 py-2 text-left hover:bg-raised"
                  aria-label={`Filter cohorts: ${c.label}`}
                >
                  <span className="flex items-center gap-2 text-xs">
                    <Icon className={`size-3.5 ${c.tone}`} />
                    {c.short}
                  </span>
                  <span className="flex items-center gap-2 text-xs">
                    <span className="text-muted">
                      {Math.round((c.count / cohorts.length) * 100)}%
                    </span>
                    <span className="w-5 text-right font-medium">
                      {c.count}
                    </span>
                    <ChevronRight className="size-3 text-muted group-hover:text-foreground" />
                  </span>
                </button>
              );
            })}
          </CardContent>
        </>
      )}
    </Card>
  );
}
