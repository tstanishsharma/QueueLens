import {
  Activity,
  ArrowUpRight,
  BookOpen,
  Boxes,
  ChevronLeft,
  ChevronRight,
  FlaskConical,
  LayoutDashboard,
  ListChecks,
  Radio,
  Settings2,
  X,
} from "lucide-react";
import type { Page } from "@/lib/types";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Tip } from "@/components/ui/tooltip";
const links = [
  { id: "overview" as const, label: "Overview", icon: LayoutDashboard },
  { id: "cohorts" as const, label: "Cohorts", icon: Boxes },
  { id: "queue" as const, label: "Review queue", icon: ListChecks },
  { id: "activity" as const, label: "Activity", icon: Activity },
];
export function Sidebar({
  page,
  onNavigate,
  collapsed,
  onCollapse,
  mobile = false,
  onClose,
  onSettings,
  onDocs,
  source,
}: {
  page: Page;
  onNavigate: (page: Page) => void;
  collapsed: boolean;
  onCollapse: () => void;
  mobile?: boolean;
  onClose?: () => void;
  onSettings: () => void;
  onDocs: () => void;
  source: "demo" | "live";
}) {
  const compact = collapsed && !mobile;
  return (
    <div className="flex h-full flex-col">
      <div
        className={cn(
          "flex h-20 shrink-0 items-center border-b px-5",
          compact ? "justify-center px-2" : "justify-between",
        )}
      >
        <button
          aria-label="QueueLens overview"
          onClick={() => onNavigate("overview")}
          className="flex items-center gap-2.5 rounded-lg"
        >
          <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-primary text-white">
            <Radio className="size-5" />
          </span>
          {!compact && (
            <span className="text-lg font-semibold tracking-tight">
              QueueLens<span className="text-link">.</span>
            </span>
          )}
        </button>
        {mobile ? (
          <Button
            size="compact"
            variant="ghost"
            aria-label="Close navigation"
            onClick={onClose}
          >
            <X />
          </Button>
        ) : null}
      </div>
      <div className="px-3 pt-6">
        {!compact && (
          <p className="mb-3 px-3 text-xs font-medium tracking-wider text-muted">
            WORKSPACE
          </p>
        )}
        <nav aria-label="Main navigation" className="space-y-1">
          {links.map(({ id, label, icon: Icon }) => (
            <Tip key={id} label={label}>
              <button
                onClick={() => onNavigate(id)}
                aria-current={page === id ? "page" : undefined}
                aria-label={label}
                className={cn(
                  "relative flex h-11 w-full items-center gap-3 rounded-lg px-3 text-left font-medium",
                  page === id
                    ? "bg-[color-mix(in_srgb,var(--link)_12%,transparent)] text-link"
                    : "text-muted hover:bg-raised hover:text-foreground",
                  compact && "justify-center px-0",
                )}
              >
                <Icon className="size-[18px] shrink-0" />
                {!compact && label}
                {page === id && !compact && (
                  <span className="ml-auto size-1.5 rounded-full bg-link" />
                )}
              </button>
            </Tip>
          ))}
        </nav>
      </div>
      <div className="mt-auto space-y-4 p-3">
        {!compact && (
          <div className="rounded-xl border bg-background p-3.5">
            <div className="flex items-center gap-2 text-xs font-medium">
              <FlaskConical className="size-4 text-link" />
              Research workspace
            </div>
            <p className="mt-2 text-xs leading-5 text-muted">
              {source === "demo"
                ? "Explore with clearly labelled illustrative data."
                : "Read saved monitoring evidence from your QueueLens API."}
            </p>
            <button
              className="mt-3 flex items-center gap-1 rounded text-xs font-medium text-link hover:underline"
              onClick={onSettings}
            >
              {source === "demo" ? "Connect your data" : "Manage connection"}
              <ArrowUpRight className="size-3.5" />
            </button>
          </div>
        )}
        <div className="space-y-1">
          {[
            { label: "Documentation", icon: BookOpen, action: onDocs },
            { label: "Settings", icon: Settings2, action: onSettings },
          ].map(({ label, icon: Icon, action }) => (
            <Tip key={label} label={label}>
              <button
                onClick={action}
                aria-label={label}
                className={cn(
                  "flex h-10 w-full items-center gap-3 rounded-lg px-3 text-muted hover:bg-raised hover:text-foreground",
                  compact && "justify-center px-0",
                )}
              >
                <Icon className="size-[18px]" />
                {!compact && label}
              </button>
            </Tip>
          ))}
        </div>
        {!mobile && (
          <div
            className={cn(
              "hidden items-center border-t pt-3 lg:flex",
              compact ? "justify-center" : "justify-between px-2",
            )}
          >
            <span className={cn("text-xs text-muted", compact && "hidden")}>
              QueueLens v0.4
            </span>
            <Button
              size="compact"
              variant="ghost"
              onClick={onCollapse}
              aria-label={compact ? "Expand sidebar" : "Collapse sidebar"}
            >
              {compact ? <ChevronRight /> : <ChevronLeft />}
            </Button>
          </div>
        )}
      </div>
    </div>
  );
}
