import { AlertCircle, Inbox, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
export function StatePanel({
  kind,
  title,
  description,
  onAction,
  action,
}: {
  kind: "empty" | "error";
  title: string;
  description: string;
  onAction?: () => void;
  action?: string;
}) {
  const Icon = kind === "error" ? AlertCircle : Inbox;
  return (
    <div
      role={kind === "error" ? "alert" : "status"}
      className="flex min-h-52 flex-col items-center justify-center px-6 py-8 text-center"
    >
      <span className="mb-4 flex size-10 items-center justify-center rounded-xl border bg-raised">
        <Icon className="size-5 text-muted" />
      </span>
      <h3 className="font-medium">{title}</h3>
      <p className="mt-2 max-w-xs text-xs leading-5 text-muted">
        {description}
      </p>
      {onAction && (
        <Button onClick={onAction} variant="outline" size="sm" className="mt-4">
          {kind === "error" && <RefreshCw />}
          {action || "Try again"}
        </Button>
      )}
    </div>
  );
}
export function SectionSkeleton({
  rows = 3,
  chart = false,
}: {
  rows?: number;
  chart?: boolean;
}) {
  return (
    <div className="space-y-4 p-6" role="status" aria-label="Loading section">
      <span className="sr-only">Loading monitoring data</span>
      {chart ? (
        <Skeleton className="h-64 w-full" />
      ) : (
        Array.from({ length: rows }, (_, i) => (
          <div key={i} className="flex gap-3">
            <Skeleton className="size-9 shrink-0 rounded-full" />
            <div className="flex-1 space-y-2">
              <Skeleton className="h-3 w-3/4" />
              <Skeleton className="h-3 w-1/2" />
            </div>
          </div>
        ))
      )}
    </div>
  );
}
