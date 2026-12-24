import { useEffect, useMemo, useState } from "react";
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  ChevronLeft,
  ChevronRight,
  Search,
  X,
} from "lucide-react";
import type { Cohort, LoadState } from "@/lib/types";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { dateLabel, number, percent } from "@/lib/utils";
import { StatusBadge, statusMeta } from "./status";
import { StatePanel, SectionSkeleton } from "./states";
import { needsAttention } from "@/lib/analytics";
export type StatusFilter = "all" | "attention" | Cohort["status"];
type SortKey = "admittedAt" | "name" | "reviewed" | "lower" | "status";
export function CohortTable({
  cohorts,
  state,
  error,
  retry,
  search,
  onSearch,
  status,
  onStatus,
  onOpen,
  clearDate,
}: {
  cohorts: Cohort[];
  state: LoadState;
  error: string;
  retry: () => void;
  search: string;
  onSearch: (v: string) => void;
  status: StatusFilter;
  onStatus: (v: StatusFilter) => void;
  onOpen: (c: Cohort) => void;
  clearDate: () => void;
}) {
  const [sort, setSort] = useState<{ key: SortKey; direction: "asc" | "desc" }>(
      { key: "admittedAt", direction: "desc" },
    ),
    [page, setPage] = useState(1),
    [size, setSize] = useState("5");
  const rows = useMemo(() => {
    const query = search.trim().toLowerCase();
    return cohorts
      .filter(
        (c) =>
          (!query ||
            `${c.name} ${c.id} ${c.model}`.toLowerCase().includes(query)) &&
          (status === "all" ||
            (status === "attention" ? needsAttention(c) : c.status === status)),
      )
      .sort((a, b) => {
        const av = a[sort.key],
          bv = b[sort.key];
        const value =
          typeof av === "number" && typeof bv === "number"
            ? av - bv
            : String(av).localeCompare(String(bv));
        return sort.direction === "asc" ? value : -value;
      });
  }, [cohorts, search, status, sort]);
  useEffect(() => setPage(1), [search, status, size, cohorts]);
  const totalPages = Math.max(1, Math.ceil(rows.length / Number(size))),
    safePage = Math.min(page, totalPages),
    start = (safePage - 1) * Number(size),
    visible = rows.slice(start, start + Number(size));
  const changeSort = (key: SortKey) =>
    setSort((p) => ({
      key,
      direction: p.key === key && p.direction === "desc" ? "asc" : "desc",
    }));
  function heading(label: string, key: SortKey) {
    const Icon =
      sort.key === key
        ? sort.direction === "asc"
          ? ArrowUp
          : ArrowDown
        : ArrowUpDown;
    return (
      <th
        scope="col"
        aria-sort={
          sort.key === key
            ? sort.direction === "asc"
              ? "ascending"
              : "descending"
            : "none"
        }
        className="px-5 py-3 text-left text-xs font-medium text-muted"
      >
        <button
          onClick={() => changeSort(key)}
          className="flex items-center gap-1.5 rounded"
          aria-label={`Sort by ${label}`}
        >
          {label}
          <Icon className="size-3" />
        </button>
      </th>
    );
  }
  const options = [
    { value: "all", label: "All decisions" },
    { value: "attention", label: "Needs attention" },
    ...Object.entries(statusMeta).map(([value, m]) => ({
      value,
      label: m.short,
    })),
  ];
  return (
    <Card
      id="cohorts"
      className="flex h-full scroll-mt-24 flex-col"
      aria-busy={state === "loading"}
    >
      <CardHeader className="flex-wrap gap-y-3">
        <div className="flex items-center gap-2.5">
          <CardTitle>Cohort monitoring</CardTitle>
          <Badge className="bg-raised text-muted">
            {state === "ready" ? cohorts.length : "—"}
          </Badge>
        </div>
        <p className="text-xs text-muted">Latest issued evidence</p>
      </CardHeader>
      <div className="flex flex-wrap items-center gap-3 px-5 pb-4">
        <div className="relative min-w-[160px] flex-1">
          <Search className="pointer-events-none absolute left-3 top-3 size-4 text-muted" />
          <Input
            value={search}
            onChange={(e) => onSearch(e.target.value)}
            placeholder="Search cohorts or models…"
            aria-label="Filter cohort table"
            className="pl-9 pr-8"
          />
          {search && (
            <button
              aria-label="Clear table search"
              onClick={() => onSearch("")}
              className="absolute right-2 top-2 flex size-6 items-center justify-center rounded text-muted"
            >
              <X className="size-3.5" />
            </button>
          )}
        </div>
        <Select
          value={status}
          onValueChange={(v) => onStatus(v as StatusFilter)}
          label="Filter decisions"
          options={options}
        />
      </div>
      {state === "loading" ? (
        <SectionSkeleton rows={5} />
      ) : state === "error" ? (
        <StatePanel
          kind="error"
          title="Cohorts could not be loaded"
          description={error}
          onAction={retry}
        />
      ) : !rows.length ? (
        <StatePanel
          kind="empty"
          title={
            search || status !== "all"
              ? "No matching cohorts"
              : "No cohorts in this period"
          }
          description={
            search || status !== "all"
              ? "Try a different search or remove your decision filter."
              : "Choose another date range or admit a cohort in Operational tools."
          }
          onAction={() => {
            if (search || status !== "all") {
              onSearch("");
              onStatus("all");
            } else clearDate();
          }}
          action={
            search || status !== "all" ? "Clear filters" : "Reset date range"
          }
        />
      ) : (
        <>
          <div className="hidden overflow-x-auto scrollbar-thin sm:block">
            <table className="w-full min-w-[620px] border-collapse">
              <thead className="border-y bg-background/40">
                <tr>
                  {heading("Cohort", "name")}
                  {heading("Reviewed", "reviewed")}
                  {heading("Risk interval", "lower")}
                  {heading("Decision", "status")}
                  <th className="w-10">
                    <span className="sr-only">Details</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {visible.map((c) => (
                  <tr
                    key={c.id}
                    className="border-b last:border-b-0 hover:bg-raised/40"
                  >
                    <td className="max-w-[210px] px-5 py-4">
                      <button
                        className="block max-w-full truncate rounded text-left font-medium hover:text-link"
                        onClick={() => onOpen(c)}
                        title={c.name}
                      >
                        {c.name}
                      </button>
                      <span
                        className="mt-1 block truncate text-xs text-muted"
                        title={c.model}
                      >
                        {c.model} <span aria-hidden>·</span>{" "}
                        {dateLabel(c.admittedAt)}
                      </span>
                    </td>
                    <td className="px-5 py-4">
                      <span className="text-xs">
                        {number(c.reviewed)}
                        <span className="text-muted">
                          {" "}
                          / {number(c.requested)}
                        </span>
                      </span>
                      <div
                        className="mt-2 h-1 w-20 overflow-hidden rounded-full bg-raised"
                        role="progressbar"
                        aria-label={`Review completion for ${c.name}`}
                        aria-valuenow={
                          c.requested
                            ? Math.round((c.reviewed / c.requested) * 100)
                            : 0
                        }
                        aria-valuemin={0}
                        aria-valuemax={100}
                      >
                        <div
                          className="h-full rounded-full bg-[var(--chart-1)]"
                          style={{
                            width: `${c.requested ? (c.reviewed / c.requested) * 100 : 0}%`,
                          }}
                        />
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-5 py-4 text-xs">
                      {percent(c.lower, 0)} – {percent(c.upper, 0)}
                    </td>
                    <td className="px-5 py-4">
                      <StatusBadge status={c.status} />
                    </td>
                    <td className="pr-3">
                      <Button
                        variant="ghost"
                        size="compact"
                        aria-label={`Inspect ${c.name}`}
                        onClick={() => onOpen(c)}
                      >
                        <ChevronRight />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="space-y-0 border-t sm:hidden">
            {visible.map((c) => (
              <button
                key={c.id}
                onClick={() => onOpen(c)}
                className="block w-full space-y-3 border-b px-5 py-4 text-left last:border-b-0 hover:bg-raised"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="font-medium">{c.name}</p>
                    <p className="mt-1 text-xs text-muted">{c.model}</p>
                  </div>
                  <ChevronRight className="mt-1 size-4 shrink-0 text-muted" />
                </div>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <StatusBadge status={c.status} />
                  <span className="text-xs text-muted">
                    {percent(c.lower, 0)}–{percent(c.upper, 0)} error
                  </span>
                </div>
                <p className="text-xs text-muted">
                  {number(c.reviewed)} / {number(c.requested)} reviewed ·{" "}
                  {dateLabel(c.admittedAt)}
                </p>
              </button>
            ))}
          </div>
          <div className="mt-auto flex flex-wrap items-center justify-between gap-3 border-t px-5 py-4 text-xs text-muted">
            <span role="status">
              Showing {start + 1}–{Math.min(start + Number(size), rows.length)}{" "}
              of {rows.length}
            </span>
            <div className="flex items-center gap-2">
              <span className="hidden xl:inline">Rows</span>
              <Select
                label="Rows per page"
                value={size}
                onValueChange={setSize}
                options={["5", "10", "20"].map((n) => ({ value: n, label: n }))}
              />
              <Button
                variant="outline"
                size="compact"
                onClick={() => setPage(safePage - 1)}
                disabled={safePage === 1}
                aria-label="Previous page"
              >
                <ChevronLeft />
              </Button>
              <span
                className="min-w-10 text-center"
                aria-label={`Page ${safePage} of ${totalPages}`}
              >
                {safePage} / {totalPages}
              </span>
              <Button
                variant="outline"
                size="compact"
                onClick={() => setPage(safePage + 1)}
                disabled={safePage === totalPages}
                aria-label="Next page"
              >
                <ChevronRight />
              </Button>
            </div>
          </div>
        </>
      )}
    </Card>
  );
}
