# QueueLens dashboard

A React/TypeScript overview for ML owners and reviewers asking, “What needs my
attention, and how much feedback are we still waiting for?” The scientific engine
and its assumptions are unchanged. Existing operational forms remain at `/tools`.

## Run the included dashboard

The release includes compiled assets. Python users do not need Node to use it:

```sh
# From the extracted QueueLens project root
python -m pip install .
queuelens
```

Open http://127.0.0.1:8000. The default view uses clearly labelled illustrative
data. **Connect your API** switches to saved protocol data. A token, when enabled,
is kept in this browser tab's sessionStorage. A local profile is not an account
login. No secret belongs in a VITE_* environment variable.

## Develop the frontend

Use Node 22 LTS or newer. Tested with Node 24 and npm 11.

```sh
cd frontend
npm ci
npm run dev
```

Open the URL printed by Vite, normally http://127.0.0.1:5173/dashboard/. Demo mode
works without Python. To use live data and Operational tools, run `queuelens` in a
second terminal. The development proxy targets http://127.0.0.1:8000. For a
different API port, copy `env.example` to `.env.local`, change `VITE_API_PROXY`,
and restart Vite. This setting is development-only and contains no token.

```sh
npm run typecheck
npm run build
npm run format
```

The build writes only `../src/queuelens/web/dashboard`. Python packaging includes
its HTML, JS, CSS, icons and local Inter fonts. Reinstall the Python package after
rebuilding if running an installed copy rather than a source checkout.

## Structure

- `src/App.tsx` composes navigation, page sections and workspace state.
- `src/components/ui` contains shadcn/ui-style source components built on Radix,
  Tailwind and class-variance-authority. Their source is editable in the project;
  there is no opaque theme package. `components.json` supports the shadcn CLI.
- `src/components/dashboard` contains reusable cards, chart panels, date picker,
  table, status badges, activity, notifications and connection/detail dialogs.
- `src/styles.css` defines the dark/light color tokens once. Tailwind defines
  spacing, typography and component radii. Semantic chart shades darken in light
  mode for contrast. Fonts are bundled locally, without runtime font requests.
- `src/data/mock-data.ts` is the isolated demo dataset. It contains 180 days so
  7-, 30- and 90-day comparisons have complete previous periods.
- `src/lib/types.ts` defines the data contract. `src/lib/api.ts` is the repository
  boundary; `schema.ts` validates live responses before rendering. Replace its loader for another API. Demo records never enter the
  backend or scientific decision log.
- `src/lib/analytics.ts` implements admission-date filtering, period comparisons,
  trend grouping and scoped CSV export. CSV text cells are protected against
  spreadsheet formula interpretation.

## Interactions and semantics

The sidebar is 240px on desktop, collapsible to 72px, 72px on tablets, and a
focus-trapped mobile drawer. Overview, Cohorts, Review queue and Activity are
working views. Search, decision filters, sortable table headers, pagination,
custom/preset dates, exports, notification acknowledgement, theme persistence,
profile/preferences, cohort detail and scientific replay are functional.

The overview reads `/v1/dashboard` with optional `protocol_id`. It never issues
or aggregates a certificate. Counts describe up to 500 recent saved cohorts and
100 activity records. Filters use cohort ADMISSION dates in UTC. Completion
counts and intervals are each cohort's latest issued snapshot, not an arrival-time
series. The throughput chart groups these snapshots by admission date. KPI
comparisons use the preceding equal-length period in the loaded dataset. Search
and decision filters apply to cohort rows and CSV exports, not portfolio KPIs.

An estimate is not displayed when unidentified. A revised cohort is shown as
suspended with `[0,1]`, never an old narrow interval presented as current. Detail
views preserve the recorded assumptions, threshold, Gamma and reason. Live replay
calls the existing read-only replay endpoint. Actual review management remains in
Operational tools.

Every section has loading, empty and error states. Semantic icons and labels
accompany colors. Keyboard focus is visible; dialogs and menus use Radix focus
management. Ctrl/Cmd+K focuses cohort search. Motion follows the device's
reduced-motion preference. The mobile table becomes readable record cards rather
than forcing horizontal page scrolling.

## Verify

Install the Python verify extra, Python Playwright and a compatible Chromium.
Then, from the project root:

```sh
python -m pip install ".[verify]" playwright
python -m playwright install chromium
python examples/verify_dashboard.py
python -m unittest discover -s tests -v
```

The dashboard check uses a disposable local database and server. It verifies
375/768/1024/1440px layouts in dark/light themes, core interactions, all data
states, live authentication, replay, reduced motion, axe WCAG-tagged checks and
that overview reads do not append to the scientific ledger. Evidence is saved
under `audit/frontend-review`. Automated accessibility checks complement the
visual/keyboard review; they are not an independent accessibility certification.

The design is ready to use locally. Public hosting still inherits the research
backend's deployment, authorization, security and retention limits.
