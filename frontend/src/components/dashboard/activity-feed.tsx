import {
  ArrowRight,
  CheckCircle2,
  ClipboardCheck,
  FileCheck2,
  Layers3,
} from "lucide-react";
import type { Activity, LoadState } from "@/lib/types";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { StatePanel, SectionSkeleton } from "./states";
import { dateLabel } from "@/lib/utils";
const icons = {
  decision: CheckCircle2,
  feedback: FileCheck2,
  review: ClipboardCheck,
  protocol: Layers3,
};
export function ActivityFeed({
  items,
  state,
  error,
  retry,
  onOpen,
  onAll,
  full = false,
}: {
  items: Activity[];
  state: LoadState;
  error: string;
  retry: () => void;
  onOpen: (id: string) => void;
  onAll: () => void;
  full?: boolean;
}) {
  const visible = full ? items : items.slice(0, 5);
  return (
    <Card className="flex h-full flex-col" aria-busy={state === "loading"}>
      <CardHeader>
        <div>
          <CardTitle>Recent activity</CardTitle>
          <p className="mt-1 text-xs text-muted">A trace of what changed</p>
        </div>
        <span className="rounded-md border bg-raised px-2 py-0.5 text-xs text-muted">
          {state === "ready" ? items.length : "—"}
        </span>
      </CardHeader>
      {state === "loading" ? (
        <SectionSkeleton rows={5} />
      ) : state === "error" ? (
        <StatePanel
          kind="error"
          title="Activity unavailable"
          description={error}
          onAction={retry}
        />
      ) : !items.length ? (
        <StatePanel
          kind="empty"
          title="No activity in this period"
          description="Recorded reviews and decisions will appear here. Events are shown in UTC."
        />
      ) : (
        <>
          <CardContent className="flex-1 pb-2">
            <ol className="space-y-0">
              {visible.map((item, i) => {
                const Icon = icons[item.kind];
                return (
                  <li
                    key={item.id}
                    className="relative flex gap-3 pb-6 last:pb-2"
                  >
                    {i < visible.length - 1 && (
                      <span className="absolute bottom-0 left-[15px] top-8 w-px bg-border" />
                    )}
                    <span className="relative flex size-8 shrink-0 items-center justify-center rounded-full border bg-raised">
                      <Icon
                        className={`size-3.5 ${item.attention ? "text-warning" : "text-muted"}`}
                      />
                    </span>
                    <div className="min-w-0 pt-0.5">
                      {item.cohortId ? (
                        <button
                          className="rounded text-left text-xs font-medium hover:text-link"
                          onClick={() => onOpen(item.cohortId!)}
                        >
                          {item.title}
                        </button>
                      ) : (
                        <p className="text-xs font-medium">{item.title}</p>
                      )}
                      <p className="mt-1 text-xs leading-5 text-muted">
                        {item.description}
                      </p>
                      <time
                        dateTime={item.at}
                        className="mt-1 block text-xs text-muted"
                      >
                        {dateLabel(item.at, {
                          month: "short",
                          day: "numeric",
                          hour: "2-digit",
                          minute: "2-digit",
                          hour12: false,
                        })}{" "}
                        UTC
                      </time>
                    </div>
                  </li>
                );
              })}
            </ol>
          </CardContent>
          {!full && (
            <div className="border-t p-3">
              <Button
                variant="ghost"
                className="w-full justify-between text-xs"
                onClick={onAll}
              >
                View all activity
                <ArrowRight />
              </Button>
            </div>
          )}
        </>
      )}
    </Card>
  );
}
