# QueueLens

### Classifier monitoring when reviews are selective and feedback arrives late.

QueueLens helps ML teams answer: **Is the model's error above our threshold, or
are we still waiting for enough feedback to tell?**

It records how reviews were selected, tracks missing labels, and produces
threshold decisions with explicit uncertainty and assumptions. A React dashboard
connects those decisions to the review queue and their replayable evidence.

**Version 0.4.0 · Research preview · Python + FastAPI · React + TypeScript**

[Quick start](#quick-start) · [How it works](#how-it-works) ·
[Research mechanism](#research-mechanism) · [Development](#development) ·
[Documentation](#documentation)

![QueueLens dark dashboard with KPI cards, review trends, cohort table and activity feed](audit/frontend-review/dark-1440.png)

*The screenshot uses labelled illustrative demo data. It is not a measured model-performance result.*

<details>
<summary>View the light theme and mobile layout</summary>

![QueueLens light dashboard](audit/frontend-review/light-1440.png)

![QueueLens mobile dashboard](audit/frontend-review/dark-375.png)

</details>

## Why QueueLens?

In a reviewed prediction stream, the labels available today can differ from the
population you want to assess. Some predictions are selected more often, some
reviews take longer, and incorrect predictions may have a different completion
pattern. Treating returned reviews as a representative sample can mislead.

QueueLens preserves selection and timing information, keeps pending feedback
visible, and reports uncertainty instead of forcing a decision when evidence is
insufficient. Its research target is the error of fixed predictions in sealed
cohorts, rather than an unrestricted claim about future production performance.

## What is included

- **Monitoring workspace:** four KPI cards, review-progress charts, cohort
  breakdown, activity feed and cohort details.
- **Working dashboard controls:** date ranges, search, sorting, pagination, CSV
  export, dark/light themes and responsive navigation.
- **Review operations:** recorded sampling probabilities, budget accounting,
  durable review jobs, expiring claims, retries and feedback ingestion.
- **Delay-sensitive monitoring:** censored arrival forecasts, explicit completion
  assumptions, sensitivity bounds and repeated-look error spending.
- **Decision evidence:** versioned configurations, fixed seeds, persisted decision
  snapshots and replay against a hash-linked append-only ledger.
- **Existing baseline:** retained operational forms, estimators and optional
  River/ADWIN experiments.

## Quick start

**Run the following commands from the extracted project root** — the folder
containing `pyproject.toml`, `src`, `frontend` and `tests`.

Use **Python 3.12** to match the verified Python environment. Python 3.14 is not
required. Internet access is needed to install dependencies. **Node.js is not
needed to run the included compiled dashboard.**

### Windows — Command Prompt

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -e ".[verify]"
python -m pip check
python -m unittest discover -s tests -v
python examples\seed_dashboard.py
python -m queuelens.launch --host 127.0.0.1 --port 8000
```

### Linux / macOS

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[verify]"
python -m pip check
python -m unittest discover -s tests -v
python examples/seed_dashboard.py
python -m queuelens.launch --host 127.0.0.1 --port 8000
```

The automated runtime checks were performed on Linux; macOS is not independently
verified. Stop and inspect any failed installation or test before continuing.

Wait for application startup to complete, then open:

| Page | Local address |
| --- | --- |
| Dashboard | http://127.0.0.1:8000/ |
| Operational and research forms | http://127.0.0.1:8000/tools |
| Interactive API documentation | http://127.0.0.1:8000/docs |
| Health check | http://127.0.0.1:8000/health |

**Keep the terminal open.** The launcher runs both the API and the scheduled
worker. Press **Ctrl+C** to stop them. These addresses work only on the computer
running the application; a GitHub repository does not host the server.

For first-time installation and troubleshooting, see the
[complete Windows guide](docs/WINDOWS_COMPLETE_SETUP.md).

### Starting again later

Activate the existing environment and run the launcher. No reinstall, test run
or reseeding is needed just to reopen the app.

```bat
.venv\Scripts\activate.bat
python -m queuelens.launch --host 127.0.0.1 --port 8000
```

The default database is `queuelens.sqlite3` in the working directory. Run from
the same project folder each time to reuse it.

## Demo data and live data

There are three distinct starting points:

| Mode | What it shows | How to use it |
| --- | --- | --- |
| Dashboard demo | Illustrative frontend records | Opens by default; no protocol required |
| Seeded baseline | Synthetic `demo-v1` / `demo-block` review example | Run `seed_dashboard.py`, then inspect it in `/tools` |
| Live research | Saved research protocols and issued cohort decisions | Create a protocol and cohort, then use **Connect your API** |

The baseline seed does **not** create a research protocol. A new live database
can therefore be empty even while the demo dashboard contains charts.

To inspect the seeded baseline, choose model `demo-v1`, batch `demo-block` and
single-batch mode in `/tools`. Replay at UTC `2026-01-01T00:00` for pending
reviews or `2026-01-01T01:00` for returned feedback.

The live overview reads saved monitoring evidence. Viewing or refreshing it does
not issue a new scientific decision. Choose a date range containing the cohort's
admission date when looking for live records.

## How it works

1. **Record predictions.** Save fixed probabilities, IDs and event timestamps.
2. **Register a protocol.** Freeze the budget, threshold, look schedule, switches
   and response assumptions.
3. **Admit a cohort before ingesting its labels.** Draw reviews, record candidate
   inclusion probabilities and reserve the review budget.
4. **Collect feedback.** Import selected labels or complete queued reviews.
   Pending labels remain visible as incomplete feedback.
5. **Issue scheduled decisions.** The worker evaluates eligible fixed cutoffs
   using information available by that cutoff.
6. **Inspect and replay.** Review the interval, assumption and decision reason,
   then reproduce the saved decision using its recorded inputs and source version.

Start with the provided two-row prediction/label CSVs for a small workflow check.
Follow [research-engine operation](docs/RESEARCH_ENGINE.md) for the exact sequence
and API endpoints. A two-item example is not evidence about future performance.

## Research mechanism

The implemented mechanism combines **delay-sensitivity bounds** with recorded
review selection and persistent error spending across eligible looks.

| Configuration switch | Role |
| --- | --- |
| `arrival_model_enabled` | Fit an advisory forecast from completed and right-censored prior reviews |
| `delay_correction_enabled` | Enable completion-count inversion when the declared response contract supports it |
| `anytime_enabled` | Apply the persistent protocol/cohort/look error-spending family |
| `decision_allocation_enabled` | Search review allocations for predicted unresolved threshold-decision time |

Selection correction remains in place when the switches are off. The original
arbitrary-delay completion envelope is retained as the baseline/fallback.

**Assumptions are part of every conclusion.** Tighter bounds require the stated
completion contract and any declared sensitivity restriction. A fitted delay
forecast does not prove these assumptions. When assumptions do not identify a
precise answer, bounds can remain wide and the system can abstain.

The target is finite error in sealed cohorts. Label corrections can suspend a
current certificate. Repeated-look validity depends on the documented spending
family; exploratory baseline endpoints do not inherit it automatically.

See [assumptions, switches and failure conditions](docs/RESEARCH_ENGINE.md) and
[mathematical notes](docs/math_notes.md). Novelty, patentability and production
readiness have not been independently established.

## Development

### Frontend

Use **Node.js 24 LTS** and npm. Keep the Python backend running on port 8000,
then open a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open the URL Vite prints, normally `http://127.0.0.1:5173/dashboard/`. Saving
React or CSS changes refreshes the development page automatically.

Before serving frontend edits through Python:

```bash
npm run typecheck
npm run build
```

The build writes to `src/queuelens/web/dashboard`. Editable Python installs use
those files directly; reinstall a non-editable package after rebuilding. The
frontend uses React, TypeScript, Vite, Tailwind CSS, editable shadcn/ui-style Radix
components, Recharts, Lucide icons and locally bundled Inter fonts.

See the [frontend guide](frontend/README.md) for theme tokens, demo data, API
validation, proxy configuration and component structure.

### Optional ML tools

From the project root with the Python environment active:

```bash
python -m pip install -e ".[ml,verify]"
python -c "import river, numpy, scipy; print('ML dependencies available')"
```

The ML extra supplies River and the scientific dependencies for experiments and
ADWIN. ADWIN describes changes in returned-review error; selective feedback and
delay also influence that signal. It is distinct from the threshold certificate.

Restart the backend after Python changes; the combined launcher does not enable
automatic backend reload.

## Verification

```bash
python -m unittest discover -s tests -v
python examples/verify_integration.py
python examples/verify_live_monitor.py
python examples/verify_research_live.py
```

The current patched suite contains **89 tests**. On Windows accounts without
symbolic-link creation privileges, the link-specific packaging test skips;
database and secret-file exclusion checks still execute. Timing-sensitive
regressions use controlled clocks rather than assuming wall-clock ticks advance.

The dashboard review covered 375, 768, 1024 and 1440-pixel layouts, both themes,
keyboard interaction, loading/error/empty states, live reads and decision replay.
Automated accessibility checks are useful evidence, not a complete WCAG audit.

Evidence and scope are recorded in:

- [Dashboard verification](audit/dashboard-verification.json)
- [Research engineering status](audit/PHASE_2_3_STATUS.md)

Earlier reports describe the versions and test counts at their recording dates.
Historical experiment outputs and synthetic coverage checks are not universal
validity guarantees or cross-dataset performance benchmarks. Browser checks also
require Playwright, Chromium and, for `verify_dashboard.py`, installed frontend
dependencies; consult each verification script before running it.

## Project structure

```text
QueueLens/
├── frontend/              React dashboard source, theme and build configuration
├── src/queuelens/         API, storage, review queue and monitoring mechanisms
│   └── web/dashboard/     Compiled dashboard included with the Python package
├── tests/                Regression and mathematical implementation checks
├── examples/             Sample CSVs, demos and integration checks
├── docs/                 Setup, architecture notes and research assumptions
├── audit/                Verification evidence, findings and scoped status reports
├── experiments/          Exploratory scripts and historical result artifacts
├── pyproject.toml        Python package and dependency configuration
└── launch_windows.bat    Convenience launcher, including optional ML installation
```

## Data, access and deployment

QueueLens is a local research application. It binds to loopback by default and
stores state in SQLite. Stop the services before copying the database for backup.
The included Git exclusions keep the default database, virtual environment,
frontend dependencies and local environment files out of new commits.

Optional `QUEUELENS_API_TOKEN` access provides one shared API access level.
Browser tokens stay in tab session storage. The static UI and API documentation
remain readable. This is not multi-user authentication or tenant isolation.

Public deployment still requires HTTPS, an appropriate authentication model,
security review and operational resource/retention policies. The hash-linked
ledger detects inconsistencies but is not resistant to an administrator rewriting
the entire chain. Preserve the matching source version when retaining decisions
for replay.

<details>
<summary>Optional Docker workflow</summary>

```bash
docker build -t queuelens:local .
docker run --rm -p 127.0.0.1:8000:8000 -v queuelens-data:/data queuelens:local
```

The image runs as a non-root user and keeps its database in the named volume.
It starts without seeded research data. The default image does not include the
optional ML extra. Container verification from earlier versions is documented
separately; it is not evidence that every later configuration was retested.

</details>

## Documentation

| Guide | Contents |
| --- | --- |
| [Complete Windows setup](docs/WINDOWS_COMPLETE_SETUP.md) | Installation, local use, Git workflow and troubleshooting |
| [Frontend development](frontend/README.md) | Components, theme, data contract and build instructions |
| [Research engine](docs/RESEARCH_ENGINE.md) | Protocols, assumptions, switches, API sequence and replay |
| [Mathematical notes](docs/math_notes.md) | Estimation and interval details |
| [Event log](docs/event-log.md) | Prediction, feedback and replay concepts |
| [Component status](docs/component_status.md) | Component-level implementation status |
| [Release status](RELEASE_STATUS.md) | Implemented scope and remaining limitations |
| [Research continuation](docs/research_status.md) | Further evaluation and independent review needs |

Earlier proposal documents and result artifacts should be read as historical
material, rather than promises of implemented or validated capabilities.

## Provenance and licensing

River supplies reused online-learning and streaming-data capabilities. The
QueueLens-specific monitoring, workflow and dashboard code was developed with AI
assistance. Research submissions should retain an accurate contribution record
and acknowledge reused methods and dependencies.

Frontend dependency notices are included in
[`frontend/THIRD_PARTY_NOTICES.txt`](frontend/THIRD_PARTY_NOTICES.txt). No
project-level license file is currently included; agree on distribution and reuse
terms with the project owner and relevant university before adding one.
