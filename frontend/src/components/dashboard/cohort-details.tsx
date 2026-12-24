import { useEffect, useState } from "react";
import { Check, ExternalLink, ShieldCheck, LoaderCircle } from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { StatusBadge } from "./status";
import type { Cohort } from "@/lib/types";
import { number, percent, dateLabel } from "@/lib/utils";
import { verifyReplay } from "@/lib/api";
export function CohortDetails({
  cohort,
  onClose,
  source,
  token,
}: {
  cohort: Cohort | null;
  onClose: () => void;
  source: "demo" | "live";
  token: string;
}) {
  const [busy, setBusy] = useState(false),
    [message, setMessage] = useState("");
  useEffect(() => {
    setMessage("");
    setBusy(false);
  }, [cohort?.id]);
  async function replay() {
    if (!cohort?.sequence) return;
    setBusy(true);
    setMessage("");
    try {
      const ok = await verifyReplay(cohort.sequence, token);
      setMessage(
        ok
          ? "Replay verified. The recorded inputs reproduce this saved decision."
          : "Replay did not reproduce this decision.",
      );
    } catch (e) {
      setMessage(
        e instanceof Error ? e.message : "Replay verification failed.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <Dialog
      open={!!cohort}
      onOpenChange={(v) => {
        if (!v) onClose();
      }}
    >
      {cohort && (
        <DialogContent>
          <Badge className="mb-4 text-muted">
            {source === "demo"
              ? "Demo record · illustrative"
              : "Saved protocol evidence"}
          </Badge>
          <DialogTitle className="pr-8 text-lg font-semibold">
            {cohort.name}
          </DialogTitle>
          <DialogDescription className="mt-1 text-sm text-muted">
            {cohort.model} · a sealed cohort of {number(cohort.population)}{" "}
            original predictions.
          </DialogDescription>
          <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
            <StatusBadge status={cohort.status} />
            <span className="text-xs text-muted">
              Threshold {percent(cohort.threshold, 0)}
            </span>
          </div>
          <div className="mt-4 rounded-xl border bg-background p-5">
            <p className="text-xs text-muted">Population error interval</p>
            <p className="mt-2 text-2xl font-semibold">
              {percent(cohort.lower)} – {percent(cohort.upper)}
            </p>
            <p className="mt-2 text-xs text-muted">
              {cohort.estimate === null
                ? "Point estimate not identified."
                : `Raw estimate: ${percent(cohort.estimate)}. See the recorded assumptions.`}
            </p>
          </div>
          <dl className="my-5 grid grid-cols-2 gap-x-4 gap-y-4 text-xs">
            <div>
              <dt className="text-muted">Reviews received</dt>
              <dd className="mt-1 font-medium">
                {number(cohort.reviewed)} / {number(cohort.requested)}
              </dd>
            </div>
            <div>
              <dt className="text-muted">Still pending at look</dt>
              <dd className="mt-1 font-medium">{number(cohort.pending)}</dd>
            </div>
            <div>
              <dt className="text-muted">Sampling policy</dt>
              <dd className="mt-1 break-words">
                {cohort.policy.replaceAll("_", " ")}
              </dd>
            </div>
            <div>
              <dt className="text-muted">Last issued look · UTC</dt>
              <dd className="mt-1">
                {cohort.asOf
                  ? dateLabel(cohort.asOf, {
                      month: "short",
                      day: "numeric",
                      hour: "2-digit",
                      minute: "2-digit",
                      hour12: false,
                    })
                  : "Not issued"}
              </dd>
            </div>
          </dl>
          <div className="space-y-4 border-t pt-5">
            <div>
              <h3 className="flex items-center gap-2 text-xs font-semibold">
                <ShieldCheck className="size-4 text-link" />
                Assumptions & scope
              </h3>
              <p className="mt-2 text-xs leading-5 text-muted">
                {cohort.assumption}
              </p>
              <p className="mt-1 text-xs text-muted">
                Completion-probability ratio Gamma:{" "}
                {cohort.gamma ?? "unbounded"}. This is an assumption, not a
                probability.
              </p>
            </div>
            <div>
              <h3 className="text-xs font-semibold">Decision reason</h3>
              <p className="mt-2 text-xs leading-5 text-muted">
                {cohort.reason}
              </p>
            </div>
          </div>
          {message && (
            <p
              role="status"
              className="mt-4 flex items-start gap-2 rounded-lg border bg-raised p-3 text-xs"
            >
              <Check className="size-4 shrink-0" />
              {message}
            </p>
          )}
          <div className="mt-6 flex flex-wrap justify-end gap-2">
            <Button variant="outline" onClick={onClose}>
              Close
            </Button>
            {source === "live" &&
              cohort.sequence &&
              cohort.status !== "suspended_revision" && (
                <Button onClick={replay} disabled={busy}>
                  {busy ? (
                    <LoaderCircle className="animate-spin" />
                  ) : (
                    <ShieldCheck />
                  )}
                  Verify replay
                </Button>
              )}
            <Button asChild variant="outline">
              <a href="/tools" target="_blank" rel="noreferrer">
                Operational tools
                <ExternalLink />
              </a>
            </Button>
          </div>
        </DialogContent>
      )}
    </Dialog>
  );
}
