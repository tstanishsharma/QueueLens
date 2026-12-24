import type { Dataset } from "./types";
const statuses = new Set([
  "within_limit",
  "alert",
  "insufficient_evidence",
  "assumption_conflict",
  "suspended_revision",
  "no_certificate",
]);
const kinds = new Set(["decision", "feedback", "review", "protocol"]);
const object = (v: unknown): v is Record<string, unknown> =>
  typeof v === "object" && v !== null && !Array.isArray(v);
const text = (v: unknown): v is string => typeof v === "string";
const finite = (v: unknown): v is number =>
  typeof v === "number" && Number.isFinite(v);
const count = (v: unknown): v is number =>
  finite(v) && Number.isSafeInteger(v) && v >= 0;
const date = (v: unknown): v is string =>
  text(v) && Number.isFinite(Date.parse(v));
/** Validate the repository boundary so an API/schema error becomes a useful
 * section error instead of crashing a status badge or date formatter. */
export function isLiveDataset(value: unknown): value is Dataset {
  if (
    !object(value) ||
    value.source !== "live" ||
    !text(value.anchor) ||
    !/^\d{4}-\d{2}-\d{2}$/.test(value.anchor) ||
    !date(value.anchor) ||
    !date(value.updatedAt) ||
    !Array.isArray(value.cohorts) ||
    !Array.isArray(value.activity)
  )
    return false;
  if (
    !(value.protocolId === null || text(value.protocolId)) ||
    !count(value.familyBudget) ||
    !count(value.familySpent)
  )
    return false;
  if (value.scope !== undefined && !text(value.scope)) return false;
  return (
    value.cohorts.every(
      (c) =>
        object(c) &&
        [
          "id",
          "name",
          "model",
          "protocolId",
          "assumption",
          "reason",
          "policy",
        ].every((k) => text(c[k])) &&
        date(c.admittedAt) &&
        (c.asOf === null || date(c.asOf)) &&
        ["population", "requested", "reviewed", "pending"].every((k) =>
          count(c[k]),
        ) &&
        text(c.status) &&
        statuses.has(c.status) &&
        finite(c.lower) &&
        finite(c.upper) &&
        c.lower >= 0 &&
        c.lower <= c.upper &&
        c.upper <= 1 &&
        (c.estimate === null || finite(c.estimate)) &&
        finite(c.threshold) &&
        c.threshold >= 0 &&
        c.threshold <= 1 &&
        (c.gamma === null || (finite(c.gamma) && c.gamma >= 1)) &&
        (c.sequence === null || (count(c.sequence) && c.sequence > 0)),
    ) &&
    value.activity.every(
      (a) =>
        object(a) &&
        ["id", "title", "description"].every((k) => text(a[k])) &&
        text(a.kind) &&
        kinds.has(a.kind) &&
        date(a.at) &&
        (a.cohortId === undefined || a.cohortId === null || text(a.cohortId)) &&
        (a.attention === undefined || typeof a.attention === "boolean"),
    )
  );
}
