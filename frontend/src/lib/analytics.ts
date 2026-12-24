import type { Cohort, DateRange, Metric } from "./types";
import { addDays, day, daysBetween, number } from "./utils";
export const needsAttention = (c: Cohort) =>
  ["alert", "assumption_conflict", "suspended_revision"].includes(c.status);
export function inRange(cohorts: Cohort[], range: DateRange) {
  return cohorts.filter(
    (c) => day(c.admittedAt) >= range.start && day(c.admittedAt) <= range.end,
  );
}
export function trend(cohorts: Cohort[], range: DateRange) {
  const span = daysBetween(range.start, range.end),
    step = span > 45 ? 7 : span > 14 ? 3 : 1;
  const result = [];
  for (let i = 0; i < span; i += step) {
    const start = addDays(range.start, i),
      end = addDays(range.start, Math.min(i + step - 1, span - 1));
    const slice = cohorts.filter(
      (c) => day(c.admittedAt) >= start && day(c.admittedAt) <= end,
    );
    result.push({
      date: start,
      requested: slice.reduce((s, c) => s + c.requested, 0),
      reviewed: slice.reduce((s, c) => s + c.reviewed, 0),
      pending: slice.reduce((s, c) => s + c.pending, 0),
      cohorts: slice.length,
    });
  }
  return result;
}
function totals(cohorts: Cohort[]) {
  const requested = cohorts.reduce((s, c) => s + c.requested, 0),
    reviewed = cohorts.reduce((s, c) => s + c.reviewed, 0);
  return [
    cohorts.filter(needsAttention).length,
    reviewed,
    cohorts.reduce((s, c) => s + c.pending, 0),
    requested ? reviewed / requested : 0,
  ];
}
export function metrics(all: Cohort[], range: DateRange): Metric[] {
  const selected = inRange(all, range),
    span = daysBetween(range.start, range.end),
    previous = inRange(all, {
      start: addDays(range.start, -span),
      end: addDays(range.start, -1),
      label: "",
    });
  const current = totals(selected),
    past = totals(previous);
  const buckets = Array.from({ length: 7 }, (_, i) => {
    const start = addDays(range.start, Math.floor((i * span) / 7)),
      end = addDays(
        range.start,
        Math.max(
          Math.floor(((i + 1) * span) / 7) - 1,
          Math.floor((i * span) / 7),
        ),
      );
    return totals(inRange(selected, { start, end, label: "" }));
  });
  const labels = [
    "Needs attention",
    "Reviewed labels",
    "Pending feedback",
    "Review completion",
  ];
  const notes = [
    "Alerts, conflicts & suspended cohorts",
    "Across the selected cohorts",
    "At the latest issued look",
    "Of requested reviews received",
  ];
  return labels.map((label, i) => {
    const change =
      previous.length && past[i] !== 0
        ? ((current[i] - past[i]) / past[i]) * 100
        : null;
    return {
      label,
      value: selected.length
        ? i === 3
          ? `${(current[i] * 100).toFixed(1)}%`
          : number(current[i])
        : "—",
      change,
      changeLabel: previous.length
        ? "vs previous period"
        : "No previous-period data",
      good: change !== null && (i === 0 || i === 2 ? change <= 0 : change >= 0),
      points: buckets.map((b) => b[i]),
      tone: i === 0 ? "warning" : i === 3 ? "success" : "primary",
      note: notes[i],
    };
  });
}
export function exportCsv(cohorts: Cohort[], source: string, range: DateRange) {
  const cell = (v: unknown) => {
    let value = v === null || v === undefined ? "" : String(v);
    if (/^[=+\-@\t\r]/.test(value)) value = "'" + value;
    return '"' + value.replaceAll('"', '""') + '"';
  };
  const keys = [
    "data_source",
    "cohort",
    "model",
    "admitted_at",
    "requested",
    "reviewed",
    "pending",
    "status",
    "lower_error",
    "upper_error",
    "as_of",
    "protocol",
  ];
  const rows = cohorts.map((c) => [
    source,
    c.name,
    c.model,
    c.admittedAt,
    c.requested,
    c.reviewed,
    c.pending,
    c.status,
    c.lower,
    c.upper,
    c.asOf,
    c.protocolId,
  ]);
  const url = URL.createObjectURL(
    new Blob(
      [
        "\ufeff" +
          [keys, ...rows].map((r) => r.map(cell).join(",")).join("\r\n"),
      ],
      { type: "text/csv;charset=utf-8;" },
    ),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = `queuelens-${source}-cohorts-${range.start}-${range.end}.csv`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
