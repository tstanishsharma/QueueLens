import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { TrendingUp, ArrowUpRight } from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { StatePanel, SectionSkeleton } from "./states";
import { dateLabel, number } from "@/lib/utils";
import type { LoadState } from "@/lib/types";
type Point = {
  date: string;
  requested: number;
  reviewed: number;
  pending: number;
  cohorts: number;
};
export function TrendChart({
  data,
  state,
  error,
  retry,
  clear,
}: {
  data: Point[];
  state: LoadState;
  error: string;
  retry: () => void;
  clear: () => void;
}) {
  const requested = data.reduce((s, p) => s + p.requested, 0),
    reviewed = data.reduce((s, p) => s + p.reviewed, 0),
    hasData = data.some((p) => p.cohorts);
  return (
    <Card
      className="flex h-full min-h-[408px] flex-col"
      aria-busy={state === "loading"}
    >
      <CardHeader>
        <div>
          <CardTitle>Review throughput</CardTitle>
          <p className="mt-1 text-xs text-muted">
            Progress of cohorts admitted in this period
          </p>
        </div>
        <div className="flex size-8 items-center justify-center rounded-lg border text-muted">
          <TrendingUp className="size-4" />
        </div>
      </CardHeader>
      {state === "loading" ? (
        <SectionSkeleton chart />
      ) : state === "error" ? (
        <StatePanel
          kind="error"
          title="Throughput unavailable"
          description={error}
          onAction={retry}
        />
      ) : !hasData ? (
        <StatePanel
          kind="empty"
          title="No review history in this period"
          description="Choose a date range containing saved cohorts to see review progress."
          onAction={clear}
          action="Reset date range"
        />
      ) : (
        <>
          <CardContent className="pb-0">
            <div className="mb-5 flex flex-wrap items-baseline gap-3">
              <p className="text-2xl font-semibold tracking-tight">
                {number(reviewed)}
                <span className="ml-2 text-sm font-normal text-muted">
                  labels received
                </span>
              </p>
              <span className="inline-flex items-center gap-1 text-xs text-success">
                <ArrowUpRight className="size-3.5" />
                {requested ? Math.round((reviewed / requested) * 100) : 0}%
                complete
              </span>
            </div>
            <div
              className="h-[224px] w-full min-w-0"
              role="img"
              aria-label={`${number(reviewed)} of ${number(requested)} selected reviews received. Each point groups cohorts by admission date.`}
            >
              <ResponsiveContainer width="100%" height="100%">
                <LineChart
                  accessibilityLayer
                  data={data}
                  margin={{ top: 8, right: 8, left: -16, bottom: 0 }}
                >
                  <CartesianGrid
                    stroke="var(--border)"
                    strokeDasharray="3 5"
                    vertical={false}
                  />
                  <XAxis
                    dataKey="date"
                    tickFormatter={(d) => dateLabel(String(d))}
                    tickLine={false}
                    axisLine={false}
                    minTickGap={30}
                    tick={{ fontSize: 12 }}
                    dy={8}
                  />
                  <YAxis
                    tickLine={false}
                    axisLine={false}
                    tick={{ fontSize: 12 }}
                    width={55}
                    tickFormatter={(v) =>
                      v >= 1000 ? `${(v / 1000).toFixed(1)}k` : String(v)
                    }
                  />
                  <Tooltip
                    contentStyle={{
                      background: "var(--card)",
                      border: "1px solid var(--border)",
                      borderRadius: 8,
                      color: "var(--foreground)",
                      fontSize: 12,
                    }}
                    labelFormatter={(v) => dateLabel(String(v))}
                    formatter={(v, name) => [
                      number(Number(v)),
                      name === "reviewed" ? "Received" : "Requested",
                    ]}
                    cursor={{ stroke: "var(--border)" }}
                  />
                  <Line
                    type="monotone"
                    dataKey="requested"
                    stroke="var(--chart-2)"
                    strokeWidth={2}
                    strokeDasharray="5 5"
                    dot={false}
                    isAnimationActive={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="reviewed"
                    stroke="var(--chart-1)"
                    strokeWidth={2.5}
                    dot={false}
                    activeDot={{ r: 4, stroke: "var(--card)", strokeWidth: 2 }}
                    isAnimationActive={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
          <div className="mt-auto flex flex-wrap items-center justify-between gap-2 border-t px-6 py-3 text-xs text-muted">
            <div className="flex gap-4">
              <span className="flex items-center gap-2">
                <i className="h-0.5 w-4 bg-[var(--chart-1)]" />
                Received
              </span>
              <span className="flex items-center gap-2">
                <i className="w-4 border-t-2 border-dashed border-[var(--chart-2)]" />
                Requested
              </span>
            </div>
            <span>Counts at latest issued looks</span>
          </div>
        </>
      )}
    </Card>
  );
}
