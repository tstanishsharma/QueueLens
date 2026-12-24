import {
  CheckCircle2,
  TriangleAlert,
  Clock3,
  ShieldAlert,
  PauseCircle,
  CalendarClock,
} from "lucide-react";
import type { CohortStatus } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
export const statusMeta = {
  within_limit: {
    label: "Within limit",
    short: "Within limit",
    icon: CheckCircle2,
    tone: "text-success",
    chart: "var(--chart-5)",
  },
  alert: {
    label: "Above threshold",
    short: "Above threshold",
    icon: TriangleAlert,
    tone: "text-danger",
    chart: "var(--chart-3)",
  },
  insufficient_evidence: {
    label: "More evidence needed",
    short: "Awaiting evidence",
    icon: Clock3,
    tone: "text-warning",
    chart: "var(--chart-1)",
  },
  assumption_conflict: {
    label: "Assumption conflict",
    short: "Assumption conflict",
    icon: ShieldAlert,
    tone: "text-danger",
    chart: "var(--chart-4)",
  },
  suspended_revision: {
    label: "Suspended",
    short: "Suspended",
    icon: PauseCircle,
    tone: "text-muted",
    chart: "var(--muted)",
  },
  no_certificate: {
    label: "Not assessed",
    short: "Not assessed",
    icon: CalendarClock,
    tone: "text-muted",
    chart: "var(--chart-2)",
  },
} satisfies Record<
  CohortStatus,
  {
    label: string;
    short: string;
    icon: typeof CheckCircle2;
    tone: string;
    chart: string;
  }
>;
export function StatusBadge({ status }: { status: CohortStatus }) {
  const m = statusMeta[status];
  const Icon = m.icon;
  return (
    <Badge className={cn("whitespace-nowrap", m.tone)}>
      <Icon className="size-3.5" />
      {m.short}
    </Badge>
  );
}
