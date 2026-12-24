import { useEffect, useState } from "react";
import {
  Database,
  FlaskConical,
  Eye,
  EyeOff,
  PlugZap,
  ShieldCheck,
} from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import type { Connection } from "@/lib/types";
export function ConnectionDialog({
  open,
  onOpenChange,
  value,
  onSave,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  value: Connection;
  onSave: (value: Connection) => void;
}) {
  const [draft, setDraft] = useState(value),
    [show, setShow] = useState(false);
  useEffect(() => {
    if (open) setDraft(value);
  }, [open, value]);
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <div className="mb-4 flex size-10 items-center justify-center rounded-xl border bg-raised">
          <Database className="size-5 text-link" />
        </div>
        <DialogTitle className="text-lg font-semibold">
          Workspace connection
        </DialogTitle>
        <DialogDescription className="mt-2 text-sm leading-6 text-muted">
          Explore the design with demo data or read saved protocols from your
          QueueLens API. This overview never issues new certificates.
        </DialogDescription>
        <div className="my-6 grid grid-cols-2 gap-3">
          {[
            {
              id: "demo" as const,
              label: "Demo workspace",
              icon: FlaskConical,
              description: "Illustrative records",
            },
            {
              id: "live" as const,
              label: "Live API",
              icon: PlugZap,
              description: "Saved protocol evidence",
            },
          ].map(({ id, label, icon: Icon, description }) => (
            <button
              key={id}
              onClick={() => setDraft((p) => ({ ...p, mode: id }))}
              aria-pressed={draft.mode === id}
              className={cn(
                "rounded-xl border p-4 text-left",
                draft.mode === id
                  ? "border-link bg-[color-mix(in_srgb,var(--link)_6%,transparent)]"
                  : "hover:bg-raised",
              )}
            >
              <Icon
                className={cn(
                  "mb-3 size-5",
                  draft.mode === id ? "text-link" : "text-muted",
                )}
              />
              <span className="block text-sm font-medium">{label}</span>
              <span className="mt-1 block text-xs text-muted">
                {description}
              </span>
            </button>
          ))}
        </div>
        {draft.mode === "live" ? (
          <div className="space-y-4">
            <label className="block space-y-2">
              <span className="text-xs font-medium">
                Protocol ID{" "}
                <span className="font-normal text-muted">(optional)</span>
              </span>
              <Input
                value={draft.protocolId}
                onChange={(e) =>
                  setDraft((p) => ({ ...p, protocolId: e.target.value }))
                }
                placeholder="Uses your most recent protocol if blank"
                aria-label="Protocol ID"
              />
            </label>
            <label className="block space-y-2">
              <span className="text-xs font-medium">
                API token{" "}
                <span className="font-normal text-muted">(if enabled)</span>
              </span>
              <div className="relative">
                <Input
                  type={show ? "text" : "password"}
                  value={draft.token}
                  autoComplete="off"
                  onChange={(e) =>
                    setDraft((p) => ({ ...p, token: e.target.value }))
                  }
                  placeholder="Bearer token"
                  aria-label="API token"
                  className="pr-12"
                />
                <button
                  onClick={() => setShow(!show)}
                  aria-label={show ? "Hide API token" : "Show API token"}
                  className="absolute right-1 top-1 flex size-8 items-center justify-center rounded text-muted"
                >
                  {show ? (
                    <EyeOff className="size-4" />
                  ) : (
                    <Eye className="size-4" />
                  )}
                </button>
              </div>
            </label>
            <p className="flex items-start gap-2 text-xs leading-5 text-muted">
              <ShieldCheck className="mt-0.5 size-4 shrink-0" />
              The token stays in this browser tab. Requests use your existing
              API origin, never a third-party service.
            </p>
          </div>
        ) : (
          <p className="rounded-lg border bg-background p-4 text-xs leading-5 text-muted">
            Demo values are illustrative and independent of your backend. They
            are not research results, operational alerts, or saved certificates.
          </p>
        )}
        <div className="mt-6 flex justify-end gap-2">
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button
            onClick={() => {
              onSave(draft);
              onOpenChange(false);
            }}
          >
            {draft.mode === "demo" ? "Use demo data" : "Connect workspace"}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
