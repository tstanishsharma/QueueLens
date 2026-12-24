# QueueLens 0.4.0

**First-time Windows setup and GitHub upload:**
[complete step-by-step guide](docs/WINDOWS_COMPLETE_SETUP.md).

The default page is now a responsive React dashboard with clearly labelled demo
and live modes. [Dashboard setup and development](frontend/README.md) explains
the new UI. Existing scientific and review forms remain at `/tools`. Compiled
assets are included, so normal Python/Windows launch does not require Node.

QueueLens now includes the approved delay-sensitivity research mechanism alongside
the audited baseline. Start with [research-engine operation](docs/RESEARCH_ENGINE.md)
and [the Windows guide](START_HERE_WINDOWS.md). Verification and limitations are
recorded in [Phase 2/3 status](audit/PHASE_2_3_STATUS.md).

The new mechanism is implemented, but scientific novelty, patentability and
production readiness remain unverified. Its tighter intervals require explicit
completion assumptions. The default arbitrary-completion contract remains
conservative. Historical result files are not current validation evidence.

QueueLens estimates classifier error when only some predictions are reviewed and
labels arrive late. It records how reviews were selected, tracks pending labels,
and supports decisions to alert, stay within a limit or request more evidence.

Start with [the Windows guide](START_HERE_WINDOWS.md).

## Run locally

```bash
python -m pip install .
python examples/seed_dashboard.py
queuelens
```

Open http://127.0.0.1:8000 after startup. The launcher runs the API and scheduled
worker together. On Windows, `launch_windows.bat` installs the ml extra, performs the setup and seeds
the example automatically. Stop with Ctrl+C.

The synthetic demonstration uses model `demo-v1` and batch `demo-block`.
Replay at UTC `2026-01-01T00:00` for pending labels or
`2026-01-01T01:00` for completed reviews.

## Application workflow

1. Import predictions from CSV or the API.
2. Select a review batch using uniform, stratified or adaptive allocation.
3. Submit selected review outcomes individually or in an atomic CSV/JSON batch.
4. Inspect population error bounds at a chosen replay time.
5. Create every target batch, then register a future plan before recording any target labels.
6. Inspect completed worker decisions and download the plan report.

The dashboard shows a single adaptive or stratified batch using Hoeffding bounds.
Rolling windows require uniform sampling over disjoint blocks. Binary KL also
requires equal sampling fractions. A schedule divides its total error allowance
equally among prespecified checks. Model predictions are fixed during each
evaluation. Independent review of the mathematical assumptions remains pending.

Install optional experiment tools with `python -m pip install ".[ml,verify]"`.
The ml extra supplies River and enables the ADWIN control. ADWIN reports changes
in observed reviewed error. Label selection and delays affect that signal.

## Development checks

```bash
python -m unittest discover -s tests -v
python examples/verify_integration.py
python examples/verify_live_monitor.py
PYTHONPATH=src python experiments/exact_estimator_check.py
```

In Windows Command Prompt use `set PYTHONPATH=src` before the last command.
Browser checks are in `examples/verify_browser.py` and require Playwright and
Chromium. Set `QUEUELENS_BROWSER` to an explicit browser executable if needed.

The cloud checks cover HTTP integration, live worker execution, transaction
rollback, concurrent identical writes, browser workflows, package builds and
finite-population enumeration. Windows Python 3.14 installation and process
handling still require a native check. [Release status](RELEASE_STATUS.md)
records the evidence and remaining scope.

## Experiments and provenance

River provides the models and streaming datasets. The QueueLens modules and
experiment scripts were developed with AI assistance in this project. Maintain
a contribution log for student implementation and university submission.

Recorded runs use `python experiments/run_recorded.py adaptive_comparison.py`.
Each run preserves a source copy, output log, software metadata and rewritten
result artifacts. External dataset caches and installed dependencies are shared.

The current results show conditional benefits from adaptive reviews and losses
when history becomes stale. Broader evaluations, independent mathematical review
and novelty assessment remain necessary for a journal manuscript.
[Research continuation](docs/research_status.md) specifies the remaining work.

## Containers

```bash
docker build -t queuelens:local .
docker run --rm -p 127.0.0.1:8000:8000 -v queuelens-data:/data queuelens:local
```

The image runs as a non-root user and stores its database in the named volume.
The container starts empty. Import predictions or use the API to create data.
The default container runtime includes the API and worker. The ml extra must be
installed separately to enable River experiments and ADWIN.

## Data and access

The default service binds to localhost. Optional bearer-token access protects API data routes. Public deployment still needs TLS, tenant isolation, request limits and an independent security review. Incoming bodies are limited to 6 MB before parsing and are still parsed in memory. CSV imports have application limits of 10,000 rows
and 5 MB. The durable review queue limits active jobs and uses deadline ordering, worker leases and retry limits. Completed records remain in SQLite, so database retention and total-process memory limits require further work.

Preserve the database by stopping the application before copying it. The
.gitignore excludes local databases, environments and secrets. A GitHub workflow
is included for Linux verification when you choose to upload a repository.

The earlier Decision.md, Blueprint.md and Presentation.md contain research
proposals beyond the current release. README.md, START_HERE_WINDOWS.md and
RELEASE_STATUS.md describe the executable application.


## Review queue and incident evidence

Queue selected reviews from the dashboard after creating an audit batch. Each
job stores a reference to its prediction. The default active-job limit is 1,000.
A full queue rejects a batch atomically with HTTP 429. Claims use expiring
tokens and retry limits. Earlier deadlines take precedence, with priority
breaking ties. Reviewers can complete a claim or return it to the queue.
Labels submitted through other import routes also reconcile completed jobs.

The incident-evidence control shows error evidence, returned and pending counts,
and observed feedback latency. The observations can leave model deterioration
and feedback disruption indistinguishable. The response explicitly retains that
uncertainty.

For optional API access control set QUEUELENS_API_TOKEN before launch and enter
the same value under API access in the dashboard. Tokens stay in browser
sessionStorage for that tab. API documentation and the static page remain
readable. The API token represents one shared access level.

## Review-driven model learning

```bash
python examples/online_review_learning.py --policy adaptive
```

This experiment trains a River model, selects reviews after prediction, and
applies training updates only when selected labels arrive. It compares frozen
and updating models under the same review budget. Pending reviews are capped
at 40 for this experiment. Both policies handled the severe label reversal
poorly in the development run, despite successfully consuming the returned
labels. Strong adaptation performance remains a research target. The experiment
uses ephemeral model state, with reproducible data and review seeds.

Use single-batch assessments for the review-trained learner. The repaired rolling default combines per-block intervals conservatively.
The optional fixed-independent pooled baseline requires stronger assumptions.

The review queue enforces an admitted-job count and retains records in SQLite.
It does not impose a global process-RAM or total-disk cap. The replay memory
experiment records the narrower Python-allocation result for selected metadata.
