# QueueLens 0.4.0 Windows setup

For the full first-time installation, React development, troubleshooting and
GitHub upload steps, use [the complete Windows guide](docs/WINDOWS_COMPLETE_SETUP.md).
It uses a Python 3.12 virtual environment and installs the optional ML layer
separately, so a scientific-package installation problem does not block the UI.

Download the 0.4.0 ZIP and extract it into a new folder. Keep your earlier source
and database as backups. Native Windows execution remains to be checked; current
runtime verification is on Linux. The remaining guide describes the retained
baseline launcher. For the research forms, open http://127.0.0.1:8000/tools and select **Delay-sensitive research
monitoring** and follow `docs/RESEARCH_ENGINE.md`. Create a protocol and admit new
prediction IDs before ingesting their labels. The existing seeded demo remains
a separate, explicitly synthetic baseline example.

This guide describes the current application. The earlier research reports
contain proposals and estimates. README.md and RELEASE_STATUS.md describe the
implemented release.

1. Download QueueLens.zip and extract all files into a new folder. Keep your
   earlier folder as a backup if it contains data you want to retain.
2. Confirm that Python runs in Command Prompt with `python --version`.
   Python 3.14 may be used for the first installation attempt. Cloud checks used
   Python 3.12. A failed installation needs its actual error investigated.
3. Double-click `launch_windows.bat`. This creates a virtual environment,
   installs QueueLens with River, seeds a synthetic demonstration and starts the API and worker.
   Package installation needs internet access. Keep the terminal open.
4. When the terminal reports that the server is ready, open
   http://127.0.0.1:8000 in your browser. The new overview starts in labelled demo
   mode. Use Connect your API to read saved research protocols. The existing
   import, review and research forms are at http://127.0.0.1:8000/tools.
5. For the seeded example use model `demo-v1`, batch `demo-block`, single-batch
   mode and threshold 30%. At UTC time `2026-01-01T00:00` it has 100 pending
   reviews. At `2026-01-01T01:00` it reports an error above the threshold.
6. To use your own predictions, expand the CSV import section. Required columns
   are `model_version,event_id,event_time,probability`. Copy the format from
   `examples/predictions.csv`. Timestamps include a timezone. Probabilities are
   finite numbers between 0 and 1.
7. Create a review batch with those prediction IDs before importing their labels.
   Use uniform sampling for rolling windows. Adaptive sampling currently supports
   single-batch decisions with the Hoeffding bound. The page shows selected IDs
   and their inclusion probabilities.
8. Submit completed labels individually or import a CSV with columns
   `model_version,event_id,arrival_time,label`. Binary labels are 0 or 1.
   Optional `revision` defaults to 1. Revisions with new contents need a new number.
   Labels must arrive at or after prediction time.
9. Set replay time at or after label arrival and load the decision. Earlier replay
   times continue to hide those labels. The UI reports pending review counts
   and uncertainty as well as the decision.
10. For future scheduled monitoring, create all its batches and register the plan before saving their labels. Enter check times and batch IDs. The worker runs due checks
    every five seconds. Use the status form to inspect progress and download its
    JSON report. Plans and completed results are immutable.
11. Press Ctrl+C in the launch terminal to stop. Data lives in
    `queuelens.sqlite3`. Preserve the database and any associated WAL files
    together while the service is active. Stop the service before copying it.

## River experiments and ADWIN

Open Command Prompt in the extracted project folder:

```bat
.venv\Scripts\activate
python -m pip install ".[ml]"
```

The Windows launcher already includes the ml extra. A manual base-package installation can add it using the command above. ADWIN's dashboard control reports changes in returned-review error.
The threshold estimate and change signal answer different monitoring questions.

## Repeatable verification

```bat
.venv\Scripts\activate
python -m pip install ".[verify]"
python examples\verify_integration.py
python experiments\exact_estimator_check.py
python examples\verify_live_monitor.py
```

The last command starts temporary processes and a temporary database. Cloud
Linux verification passed. Windows process handling still needs checking.
Browser checks additionally require Playwright and Chromium. They are optional
development checks, documented in `examples/verify_browser.py`.

## GitHub

Keep a private repository while reviewing IP disclosure with VIT. Git is optional
for local use. The included .gitignore excludes virtual environments, secrets
and local databases. Review staged files before committing. Account connection
and publishing have not been performed in this session.

If setup fails, retain the exact command and error text. Avoid changing multiple
package versions simultaneously. An existing Python 3.12 installation can be
used with `py -3.12 -m venv .venv` in a fresh project folder.


## Review queue workflow

After selecting a review batch, open Review queue and enter its model version,
batch ID and future UTC deadline. Queue the selected requests, then claim one
using a reviewer name. Complete it with the correct class or return it for retry.
A claim expires after five minutes in the dashboard. Refreshing the queue recovers
expired claims. Keep the source evidence associated with each prediction ID
available to reviewers.

The queue bounds active jobs to 1,000 by default. It keeps completed history in
SQLite. This bounds admitted work, while total database growth still needs a
retention policy for long-running deployments.

Optional token access can be enabled by setting QUEUELENS_API_TOKEN in the
terminal before starting the launcher. Enter the same secret in API access on
the page. This is shared-token access for a private pilot. External deployments
require HTTPS and an independent security review.


For the provided two-row prediction CSV, use a review budget of 2 with the uniform
policy. A budget must not exceed its batch population. Use independent random
seeds for partially sampled batches that will share a rolling window. Reusing
the same seed for those batches is rejected.
