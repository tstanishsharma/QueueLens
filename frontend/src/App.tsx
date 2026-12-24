import { useEffect, useMemo, useRef, useState, type RefObject } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  ChevronDown,
  ChevronRight,
  Database,
  Download,
  ExternalLink,
  FlaskConical,
  Menu,
  Moon,
  RefreshCw,
  Search,
  ShieldCheck,
  Sun,
  TriangleAlert,
  UserRound,
} from "lucide-react";
import type { Cohort, Connection, DateRange, Page } from "@/lib/types";
import { useDashboard } from "@/hooks/use-dashboard";
import { DEMO_ANCHOR } from "@/data/mock-data";
import { addDays, dateLabel, day, number } from "@/lib/utils";
import {
  exportCsv,
  inRange,
  metrics,
  needsAttention,
  trend,
} from "@/lib/analytics";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Sheet } from "@/components/ui/sheet";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Tip, TooltipProvider } from "@/components/ui/tooltip";
import { Sidebar } from "@/components/dashboard/sidebar";
import { KpiCard } from "@/components/dashboard/kpi-card";
import { TrendChart } from "@/components/dashboard/trend-chart";
import { Breakdown } from "@/components/dashboard/breakdown";
import {
  CohortTable,
  type StatusFilter,
} from "@/components/dashboard/cohort-table";
import { ActivityFeed } from "@/components/dashboard/activity-feed";
import { CohortDetails } from "@/components/dashboard/cohort-details";
import { DateRangePicker } from "@/components/dashboard/date-range-picker";
import { ConnectionDialog } from "@/components/dashboard/connection-dialog";
import { Notifications } from "@/components/dashboard/notifications";
import { StatePanel } from "@/components/dashboard/states";

function stored(which: "localStorage" | "sessionStorage", key: string) {
  try {
    return window[which].getItem(key);
  } catch {
    return null;
  }
}
function persist(
  which: "localStorage" | "sessionStorage",
  key: string,
  value: string,
) {
  try {
    window[which].setItem(key, value);
  } catch {
    /* In private contexts the current view still works. */
  }
}
function initialConnection(): Connection {
  try {
    const value = JSON.parse(
      stored("sessionStorage", "queuelens-dashboard-connection") || "{}",
    );
    return {
      mode: value.mode === "live" ? "live" : "demo",
      protocolId: typeof value.protocolId === "string" ? value.protocolId : "",
      token: stored("sessionStorage", "queuelens-token") || "",
    };
  } catch {
    return { mode: "demo", protocolId: "", token: "" };
  }
}
const pageNames: Record<Page, string> = {
  overview: "Overview",
  cohorts: "Cohorts",
  queue: "Review queue",
  activity: "Activity",
};
const headlines: Record<Page, [string, string]> = {
  overview: [
    "Monitoring overview",
    "A clear view of model risk and review health.",
  ],
  cohorts: [
    "Cohort explorer",
    "Inspect saved predictions and the evidence behind each decision.",
  ],
  queue: [
    "Review queue",
    "See where feedback is pending and move reviews forward.",
  ],
  activity: [
    "Workspace activity",
    "Follow the recorded changes behind your monitoring evidence.",
  ],
};
export default function App() {
  const [page, setPage] = useState<Page>("overview"),
    [collapsed, setCollapsed] = useState(
      stored("localStorage", "queuelens-sidebar") === "collapsed",
    ),
    [mobileOpen, setMobileOpen] = useState(false),
    [tablet, setTablet] = useState(window.innerWidth < 1024);
  const [theme, setTheme] = useState(
    stored("localStorage", "queuelens-theme") === "light" ? "light" : "dark",
  );
  const [connection, setConnection] = useState<Connection>(initialConnection),
    [connectionOpen, setConnectionOpen] = useState(false),
    [info, setInfo] = useState<"docs" | "profile" | "preferences" | null>(null);
  const { data, state, error, refresh } = useDashboard(connection);
  const [range, setRange] = useState<DateRange>({
    start: addDays(DEMO_ANCHOR, -29),
    end: DEMO_ANCHOR,
    label: "Last 30 days",
  });
  const [search, setSearch] = useState(""),
    [status, setStatus] = useState<StatusFilter>("all"),
    [selected, setSelected] = useState<Cohort | null>(null),
    [notice, setNotice] = useState("");
  const desktopSearch = useRef<HTMLInputElement>(null),
    mobileSearch = useRef<HTMLInputElement>(null),
    lastSource = useRef("");
  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
    document
      .querySelector('meta[name="theme-color"]')
      ?.setAttribute("content", theme === "dark" ? "#0B0F19" : "#F8FAFC");
    persist("localStorage", "queuelens-theme", theme);
  }, [theme]);
  useEffect(() => {
    const media = window.matchMedia("(max-width:1023px)");
    const listener = () => setTablet(media.matches);
    media.addEventListener("change", listener);
    return () => media.removeEventListener("change", listener);
  }, []);
  useEffect(() => {
    const keydown = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement;
      if (
        (event.key === "k" && (event.ctrlKey || event.metaKey)) ||
        (event.key === "/" &&
          !["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName))
      ) {
        event.preventDefault();
        const input =
          window.innerWidth >= 1280
            ? desktopSearch.current
            : mobileSearch.current;
        input?.focus();
      }
    };
    window.addEventListener("keydown", keydown);
    return () => window.removeEventListener("keydown", keydown);
  }, []);
  useEffect(() => {
    if (state !== "ready" || !data) return;
    const key = `${data.source}:${data.protocolId}:${data.anchor}`;
    if (key !== lastSource.current) {
      lastSource.current = key;
      setRange({
        start: addDays(data.anchor, -29),
        end: data.anchor,
        label: "Last 30 days",
      });
      setStatus("all");
      setSearch("");
    }
  }, [data, state]);
  useEffect(() => {
    document.title = `QueueLens · ${pageNames[page]}`;
  }, [page]);
  const cohorts = useMemo(
    () => inRange(data?.cohorts || [], range),
    [data, range],
  );
  const activity = useMemo(
    () =>
      (data?.activity || []).filter(
        (a) => day(a.at) >= range.start && day(a.at) <= range.end,
      ),
    [data, range],
  );
  const cards = useMemo(
    () => metrics(data?.cohorts || [], range),
    [data, range],
  );
  const chart = useMemo(() => trend(cohorts, range), [cohorts, range]);
  const exportRows = useMemo(() => {
    const query = search.trim().toLowerCase();
    return cohorts.filter(
      (c) =>
        (!query ||
          `${c.name} ${c.id} ${c.model}`.toLowerCase().includes(query)) &&
        (status === "all" ||
          (status === "attention" ? needsAttention(c) : c.status === status)),
    );
  }, [cohorts, search, status]);
  const attention = cohorts.filter(needsAttention).length;
  const anchor = data?.anchor || DEMO_ANCHOR;
  function resetRange() {
    setRange({
      start: addDays(anchor, -29),
      end: anchor,
      label: "Last 30 days",
    });
  }
  function navigate(next: Page) {
    setPage(next);
    setMobileOpen(false);
    setNotice("");
    window.scrollTo({ top: 0, behavior: "instant" });
  }
  function saveConnection(next: Connection) {
    setConnection(next);
    persist(
      "sessionStorage",
      "queuelens-dashboard-connection",
      JSON.stringify({ mode: next.mode, protocolId: next.protocolId }),
    );
    persist("sessionStorage", "queuelens-token", next.token);
    setNotice("");
  }
  function openById(id: string) {
    const item = data?.cohorts.find((c) => c.id === id);
    if (item) setSelected(item);
    else
      setNotice(
        "This activity refers to a cohort outside the currently loaded snapshot. Open Operational tools for the full history.",
      );
  }
  function chooseCategory(next: Cohort["status"]) {
    setStatus(next);
    setSearch("");
    requestAnimationFrame(() =>
      document.getElementById("cohorts")?.scrollIntoView({
        behavior: window.matchMedia("(prefers-reduced-motion:reduce)").matches
          ? "instant"
          : "smooth",
        block: "start",
      }),
    );
  }
  function download() {
    exportCsv(exportRows, connection.mode, range);
    setNotice(
      `Exported ${exportRows.length} ${connection.mode === "demo" ? "illustrative" : "saved"} cohorts as CSV.`,
    );
  }
  const sidebarProps = {
    page,
    onNavigate: navigate,
    collapsed: collapsed || tablet,
    onCollapse: () =>
      setCollapsed((p) => {
        persist(
          "localStorage",
          "queuelens-sidebar",
          p ? "expanded" : "collapsed",
        );
        return !p;
      }),
    onSettings: () => setConnectionOpen(true),
    onDocs: () => setInfo("docs"),
    source: connection.mode,
  };
  const datePicker = (
    <DateRangePicker value={range} onChange={setRange} anchor={anchor} />
  );
  function searchInput(ref: RefObject<HTMLInputElement | null>) {
    return (
      <div className="relative min-w-0 flex-1 xl:w-56 xl:flex-none">
        <Search className="pointer-events-none absolute left-3 top-3 size-4 text-muted" />
        <Input
          ref={ref}
          aria-label="Search cohorts"
          placeholder="Search cohorts…"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            if (page === "activity" || page === "queue") setPage("cohorts");
          }}
          className="bg-card pl-9 pr-3 xl:pr-12"
        />
        <kbd className="pointer-events-none absolute right-3 top-3 hidden text-xs text-muted xl:block">
          ⌘ K
        </kbd>
      </div>
    );
  }
  return (
    <TooltipProvider delayDuration={200}>
      <a
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[100] focus:rounded-lg focus:bg-primary focus:px-4 focus:py-3 focus:text-white"
        href="#main-content"
      >
        Skip to main content
      </a>
      <aside
        className={`fixed inset-y-0 left-0 z-40 hidden w-[72px] border-r bg-card md:block ${collapsed ? "lg:w-[72px]" : "lg:w-[240px]"}`}
      >
        <Sidebar {...sidebarProps} />
      </aside>
      <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
        <Sidebar
          {...sidebarProps}
          mobile
          onClose={() => setMobileOpen(false)}
        />
      </Sheet>
      <div
        className={`min-h-screen min-w-0 md:pl-[72px] ${collapsed ? "lg:pl-[72px]" : "lg:pl-[240px]"}`}
      >
        <header className="sticky top-0 z-30 border-b bg-background">
          <div className="mx-auto flex h-20 max-w-[1600px] items-center gap-3 px-4 sm:px-6 lg:px-8">
            <Button
              size="icon"
              variant="ghost"
              className="-ml-2 md:hidden"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
            >
              <Menu />
            </Button>
            <div className="flex min-w-0 items-center gap-2">
              <span className="hidden text-muted sm:inline">Workspace</span>
              <ChevronRight className="hidden size-3.5 text-muted sm:block" />
              <span className="truncate font-medium">{pageNames[page]}</span>
            </div>
            <div className="ml-auto flex items-center gap-2 sm:gap-3">
              <div className="mr-1 hidden items-center gap-3 xl:flex">
                {searchInput(desktopSearch)}
                {datePicker}
              </div>
              <div className="flex items-center gap-0.5 sm:gap-1">
                <Notifications
                  items={activity}
                  onOpen={openById}
                  onAll={() => navigate("activity")}
                />
                <Tip
                  label={
                    theme === "dark"
                      ? "Switch to light theme"
                      : "Switch to dark theme"
                  }
                >
                  <Button
                    size="icon"
                    variant="ghost"
                    onClick={() =>
                      setTheme(theme === "dark" ? "light" : "dark")
                    }
                    aria-label={
                      theme === "dark"
                        ? "Switch to light theme"
                        : "Switch to dark theme"
                    }
                  >
                    {theme === "dark" ? <Sun /> : <Moon />}
                  </Button>
                </Tip>
              </div>
              <span className="mx-1 hidden h-6 w-px bg-border sm:block" />
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button
                    variant="ghost"
                    className="gap-2 px-0 sm:px-1"
                    aria-label="Open profile menu"
                  >
                    <span className="flex size-8 items-center justify-center rounded-full border bg-raised text-xs font-semibold">
                      TS
                    </span>
                    <ChevronDown className="hidden size-3.5 text-muted sm:block" />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                  <div className="px-3 py-2">
                    <p className="text-sm font-medium">Tanish Sharma</p>
                    <p className="text-xs text-muted">
                      Local workspace profile
                    </p>
                  </div>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem onSelect={() => setInfo("profile")}>
                    <UserRound />
                    Workspace details
                  </DropdownMenuItem>
                  <DropdownMenuItem onSelect={() => setInfo("preferences")}>
                    <Sun />
                    Display preferences
                  </DropdownMenuItem>
                  <DropdownMenuItem onSelect={() => setConnectionOpen(true)}>
                    <Database />
                    Manage connection
                  </DropdownMenuItem>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem asChild>
                    <a href="/tools" target="_blank" rel="noreferrer">
                      <ExternalLink />
                      Operational tools
                    </a>
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </div>
          </div>
          <div className="mx-auto flex max-w-[1600px] items-center gap-3 px-4 pb-4 sm:px-6 lg:px-8 xl:hidden">
            {searchInput(mobileSearch)}
            {datePicker}
          </div>
        </header>
        <main
          id="main-content"
          tabIndex={-1}
          className="mx-auto max-w-[1600px] space-y-6 px-4 py-6 outline-none sm:px-6 lg:px-8 lg:py-8"
        >
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="mb-2 flex items-center gap-2">
                <Badge className="gap-1.5 border-border bg-card text-muted">
                  {connection.mode === "demo" ? (
                    <FlaskConical className="size-3" />
                  ) : (
                    <Database className="size-3" />
                  )}
                  {connection.mode === "demo"
                    ? "Demo workspace"
                    : "Live protocol"}
                </Badge>
                <span className="text-xs text-muted">
                  {dateLabel(range.start)} –{" "}
                  {dateLabel(range.end, {
                    month: "short",
                    day: "numeric",
                    year: "numeric",
                  })}
                </span>
              </div>
              <h1 className="text-2xl font-semibold tracking-[-.035em]">
                {headlines[page][0]}
              </h1>
              <p className="mt-2 leading-6 text-muted">{headlines[page][1]}</p>
            </div>
            <div className="flex gap-2">
              <Tip label="Reload the workspace snapshot">
                <Button
                  variant="outline"
                  size="icon"
                  onClick={refresh}
                  disabled={state === "loading"}
                  aria-label="Refresh data"
                >
                  <RefreshCw
                    className={state === "loading" ? "animate-spin" : ""}
                  />
                </Button>
              </Tip>
              <Button
                variant="outline"
                onClick={download}
                disabled={state !== "ready" || !exportRows.length}
              >
                <Download />
                Export CSV
              </Button>
            </div>
          </div>
          {connection.mode === "demo" ? (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border bg-card px-4 py-3">
              <p className="flex items-center gap-2 text-xs text-muted">
                <FlaskConical className="size-4 shrink-0 text-link" />
                <span>
                  Illustrative data. These are not live monitoring results.
                </span>
              </p>
              <button
                onClick={() => setConnectionOpen(true)}
                className="inline-flex items-center gap-1 rounded text-xs font-medium text-link hover:underline"
              >
                Connect your API
                <ArrowUpRight className="size-3.5" />
              </button>
            </div>
          ) : (
            <div className="flex flex-wrap items-center justify-between gap-3 text-xs text-muted">
              <span className="min-w-0 break-all">
                Protocol:{" "}
                <span className="text-foreground">
                  {state === "ready" && data?.source === "live"
                    ? data.protocolId || "No protocol registered"
                    : connection.protocolId || "Loading latest protocol"}
                </span>{" "}
                · cohorts grouped by admission date
              </span>
              <button
                onClick={() => setConnectionOpen(true)}
                className="rounded text-link hover:underline"
              >
                Connection settings
              </button>
              {state === "ready" && data?.source === "live" && data.scope && (
                <p className="w-full leading-5">{data.scope}</p>
              )}
            </div>
          )}
          {state === "error" && (
            <div
              role="alert"
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-danger bg-card p-4"
            >
              <p className="flex items-start gap-2 text-xs text-danger">
                <TriangleAlert className="mt-0.5 size-4 shrink-0" />
                {error}
              </p>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setConnectionOpen(true)}
              >
                Update connection
              </Button>
            </div>
          )}
          {notice && (
            <div
              role="status"
              className="flex items-start gap-2 rounded-lg border bg-card p-3 text-xs text-muted"
            >
              <ShieldCheck className="size-4 shrink-0 text-link" />
              {notice}
            </div>
          )}
          {page !== "activity" && (
            <section
              aria-label="Monitoring key metrics"
              className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4"
            >
              {cards.map((m) => (
                <KpiCard key={m.label} metric={m} state={state} />
              ))}
            </section>
          )}
          {page === "overview" && (
            <>
              {state === "ready" && attention > 0 && (
                <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border bg-card px-5 py-4">
                  <div className="flex items-start gap-3">
                    <span className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-lg bg-[color-mix(in_srgb,var(--warning)_10%,transparent)] text-warning">
                      <TriangleAlert className="size-4" />
                    </span>
                    <div>
                      <h2 className="text-sm font-medium">
                        {attention} cohorts need your attention
                      </h2>
                      <p className="mt-1 text-xs leading-5 text-muted">
                        Review threshold breaches, conflicting assumptions and
                        corrected labels.
                      </p>
                    </div>
                  </div>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      setStatus("attention");
                      setSearch("");
                      navigate("cohorts");
                    }}
                  >
                    Review cohorts
                    <ArrowRight />
                  </Button>
                </div>
              )}
              <section
                className="grid items-stretch gap-6 xl:grid-cols-3"
                aria-label="Monitoring trends"
              >
                <div className="min-w-0 xl:col-span-2">
                  <TrendChart
                    data={chart}
                    state={state}
                    error={error}
                    retry={refresh}
                    clear={resetRange}
                  />
                </div>
                <Breakdown
                  cohorts={cohorts}
                  state={state}
                  error={error}
                  retry={refresh}
                  onSelect={chooseCategory}
                  clear={resetRange}
                />
              </section>
              <section
                className="grid items-stretch gap-6 xl:grid-cols-3"
                aria-label="Cohorts and activity"
              >
                <div className="min-w-0 xl:col-span-2">
                  <CohortTable
                    cohorts={cohorts}
                    state={state}
                    error={error}
                    retry={refresh}
                    search={search}
                    onSearch={setSearch}
                    status={status}
                    onStatus={setStatus}
                    onOpen={setSelected}
                    clearDate={resetRange}
                  />
                </div>
                <ActivityFeed
                  items={activity}
                  state={state}
                  error={error}
                  retry={refresh}
                  onOpen={openById}
                  onAll={() => navigate("activity")}
                />
              </section>
            </>
          )}
          {page === "cohorts" && (
            <CohortTable
              cohorts={cohorts}
              state={state}
              error={error}
              retry={refresh}
              search={search}
              onSearch={setSearch}
              status={status}
              onStatus={setStatus}
              onOpen={setSelected}
              clearDate={resetRange}
            />
          )}
          {page === "activity" && (
            <div className="max-w-4xl">
              <ActivityFeed
                full
                items={activity}
                state={state}
                error={error}
                retry={refresh}
                onOpen={openById}
                onAll={() => navigate("activity")}
              />
            </div>
          )}
          {page === "queue" && (
            <Card>
              <CardHeader>
                <div>
                  <CardTitle>Pending feedback</CardTitle>
                  <p className="mt-1 text-xs text-muted">
                    Up to 20 cohorts with pending feedback at the latest issued
                    look
                  </p>
                </div>
                <Button asChild variant="outline" size="sm">
                  <a href="/tools" target="_blank" rel="noreferrer">
                    Manage reviews
                    <ExternalLink />
                  </a>
                </Button>
              </CardHeader>
              <CardContent>
                {state === "error" ? (
                  <StatePanel
                    kind="error"
                    title="Review summary unavailable"
                    description={error}
                    onAction={refresh}
                  />
                ) : state === "loading" ? (
                  <p role="status" className="py-10 text-muted">
                    Loading review summaries…
                  </p>
                ) : !cohorts.filter((c) => c.pending > 0).length ? (
                  <StatePanel
                    kind="empty"
                    title="No pending feedback in this period"
                    description="Review counts are snapshots of issued looks. Use Operational tools to inspect live queue capacity."
                  />
                ) : (
                  <div className="divide-y">
                    {cohorts
                      .filter((c) => c.pending > 0)
                      .slice(0, 20)
                      .map((c) => (
                        <button
                          key={c.id}
                          onClick={() => setSelected(c)}
                          className="flex w-full items-center justify-between gap-4 py-4 text-left hover:text-link"
                        >
                          <div className="min-w-0 flex-1">
                            <p className="font-medium">{c.name}</p>
                            <p className="mt-1 text-xs text-muted">{c.model}</p>
                          </div>
                          <span className="flex shrink-0 items-center gap-3 text-xs text-muted">
                            {number(c.pending)} pending
                            <ChevronRight className="size-4" />
                          </span>
                        </button>
                      ))}
                  </div>
                )}
              </CardContent>
            </Card>
          )}
          <footer className="flex flex-wrap items-center justify-between gap-3 border-t pt-5 text-xs leading-5 text-muted">
            <p>
              Intervals describe sealed cohorts, not future model performance.
            </p>
            <div className="flex flex-wrap gap-4">
              <span>
                {state === "ready" && data
                  ? `Snapshot ${dateLabel(data.updatedAt, { hour: "2-digit", minute: "2-digit", hour12: false })} UTC`
                  : "Snapshot unavailable"}
              </span>
              <button
                className="rounded hover:text-foreground"
                onClick={() => setInfo("docs")}
              >
                How to read this dashboard
              </button>
            </div>
          </footer>
        </main>
      </div>
      <ConnectionDialog
        open={connectionOpen}
        onOpenChange={setConnectionOpen}
        value={connection}
        onSave={saveConnection}
      />
      <CohortDetails
        cohort={selected}
        onClose={() => setSelected(null)}
        source={connection.mode}
        token={connection.token}
      />
      <Dialog
        open={info !== null}
        onOpenChange={(v) => {
          if (!v) setInfo(null);
        }}
      >
        <DialogContent>
          <DialogTitle className="pr-8 text-lg font-semibold">
            {info === "docs"
              ? "Reading your monitoring evidence"
              : info === "profile"
                ? "Workspace details"
                : "Display preferences"}
          </DialogTitle>
          <DialogDescription className="mt-2 text-sm leading-6 text-muted">
            {info === "docs"
              ? "A practical guide to the signals on this page."
              : info === "profile"
                ? "Your local QueueLens environment and current data source."
                : "Choose a comfortable workspace appearance."}
          </DialogDescription>
          {info === "docs" ? (
            <div className="mt-6 space-y-5 text-sm">
              <div>
                <h3 className="font-medium">1. Start with attention items</h3>
                <p className="mt-1 text-xs leading-5 text-muted">
                  Above-threshold decisions, assumption conflicts and revised
                  labels need different responses. Inspect a cohort before
                  acting.
                </p>
              </div>
              <div>
                <h3 className="font-medium">
                  2. Read intervals with their assumptions
                </h3>
                <p className="mt-1 text-xs leading-5 text-muted">
                  A wide interval or pending feedback can mean there is not
                  enough evidence. A fitted arrival forecast does not establish
                  a valid completion assumption.
                </p>
              </div>
              <div>
                <h3 className="font-medium">3. Keep time and scope explicit</h3>
                <p className="mt-1 text-xs leading-5 text-muted">
                  Filters use cohort admission dates in UTC. Review counts and
                  error intervals come from each cohort's latest issued look.
                  Previous-period comparisons use the same number of days. The
                  live overview loads up to 500 recent cohorts and 100 activity
                  records.
                </p>
              </div>
              <div className="flex flex-wrap gap-2 border-t pt-4">
                <Button asChild variant="outline">
                  <a href="/tools" target="_blank" rel="noreferrer">
                    <BookOpen />
                    Operational tools
                    <ExternalLink />
                  </a>
                </Button>
                <Button asChild variant="outline">
                  <a href="/docs" target="_blank" rel="noreferrer">
                    API reference
                    <ExternalLink />
                  </a>
                </Button>
              </div>
            </div>
          ) : info === "profile" ? (
            <dl className="mt-6 space-y-4 text-sm">
              {[
                ["Profile", "Tanish Sharma · local browser profile"],
                [
                  "Data source",
                  connection.mode === "demo"
                    ? "Illustrative demo workspace"
                    : "QueueLens API",
                ],
                ["Protocol", data?.protocolId || "Not connected"],
                ["Dashboard version", "0.4.0"],
                [
                  "Authentication",
                  "Local profile only; API access uses your configured token",
                ],
              ].map(([label, value]) => (
                <div key={label} className="border-b pb-3 last:border-b-0">
                  <dt className="text-xs text-muted">{label}</dt>
                  <dd className="mt-1 break-words">{value}</dd>
                </div>
              ))}
            </dl>
          ) : (
            <div className="mt-6">
              <div className="grid grid-cols-2 gap-3">
                <Button
                  variant={theme === "dark" ? "default" : "outline"}
                  aria-pressed={theme === "dark"}
                  onClick={() => setTheme("dark")}
                >
                  <Moon />
                  Dark theme
                </Button>
                <Button
                  variant={theme === "light" ? "default" : "outline"}
                  aria-pressed={theme === "light"}
                  onClick={() => setTheme("light")}
                >
                  <Sun />
                  Light theme
                </Button>
              </div>
              <p className="mt-4 text-xs leading-5 text-muted">
                Your theme is saved on this browser. Reduced-motion preferences
                follow your device settings automatically.
              </p>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </TooltipProvider>
  );
}
