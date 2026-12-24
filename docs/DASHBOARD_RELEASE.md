# QueueLens 0.4.0 — dashboard redesign

The new default page is a React/TypeScript dashboard using Vite, Tailwind,
source-owned shadcn/ui/Radix primitives, Recharts, Lucide and locally bundled Inter.
It has a 240/72px sidebar, mobile drawer, top bar, KPI/sparkline row, throughput
chart, decision breakdown, cohort table, activity feed and dark/light themes.
Theme tokens live in one CSS file. Every data section handles loading, empty and
error states. Date filters use admission dates; CSV exports respect table search
and status filters.

Demo data is isolated and conspicuously labelled. Live mode uses a new read-only
`GET /v1/dashboard` adapter. The adapter does not run the worker, issue or aggregate
certificates, or append ledger events. The existing research/queue forms remain
at `/tools`, and scientific APIs remain available. The underlying statistical
modules and their assumptions are unchanged.

The visual review corrected uneven row/card alignment, clipped mobile search,
incomplete previous-period demo history, and missing accessible names on chart
segments. Automated browser checks exercise dates, sorting, search, pagination,
exports, notifications, profile/preferences, sidebar/drawer, details, error and
empty states, delayed loading, live token authentication and saved-decision replay.
Screenshots cover 375, 768, 1024 and 1440 pixels in both themes. Axe checks and
manual keyboard/focus/reduced-motion checks complement visual inspection.

This upgrades the presentation layer. The backend remains a research system;
public deployment still needs its previously documented security, authorization,
retention, scalability and independent statistical review. Automated accessibility
checks are not an independent accessibility certification.

See `frontend/README.md` for setup, architecture and verification commands, and
`audit/frontend-review/verification.json` for the current browser results.
