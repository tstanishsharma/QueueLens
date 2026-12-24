# QueueLens: complete Windows setup and GitHub guide

These instructions use **Command Prompt (cmd.exe)**, not PowerShell or Git Bash.
Run one section at a time. If a command fails, stop at that command and keep its
full error. Do not continue past a failed installation.

The app was verified in Linux. This guide is for native Windows; Windows and your
Python 3.14 installation have not been verified remotely. Use Python 3.12 in a new
virtual environment to match the Python version used for the verification.

## 1. Understand the links

- The ZIP attachment in the chat downloads the project. `/workspace/...` is a
  cloud file location, not a website you can type into your laptop browser.
- `http://127.0.0.1:8000` and `http://localhost:8000` mean **this computer**. They
  work only while the QueueLens server is running on the same computer.
- Uploading code to GitHub does not start a server or publish this Python app.
- Do not double-click the built dashboard's `index.html`. It needs the server.

## 2. Install the tools

Install these tools using their official Windows installers:

1. **Python 3.12, 64-bit**: https://www.python.org/downloads/release/python-31210/
   Select the Windows installer (64-bit). Include the Python launcher and pip.
   You can keep Python 3.14 installed alongside it.
2. **Git for Windows**: https://git-scm.com/download/win
   Allow Git to be used from the command line. Defaults are otherwise suitable.
3. **Node.js 24 LTS**: https://nodejs.org/en/download
   Include npm. Needed for editing/rebuilding React, not for running the included
   compiled dashboard.
4. **Visual Studio Code** (recommended editor): https://code.visualstudio.com/
   Enable its Add to PATH option if you want the `code .` command.

Close old terminals. Open a NEW **Command Prompt** from the Windows Start menu.
Run:

```bat
py -0p
py -3.12 --version
git --version
node --version
npm --version
```

The second command should say Python 3.12.x. Node should say v24.x. If a command
is not recognized, fix that tool's installation before moving on. `python
--version` may still say 3.14; the explicit `py -3.12` below selects 3.12.

## 3. Download and extract a fresh project folder

1. Download **QueueLens-0.4.0-Windows-Setup.zip** from the chat attachment.
2. Right-click it and choose **Extract All**.
3. Extract to `C:\Users\YOUR_WINDOWS_NAME\source\QueueLens`.
   Use your actual Windows user folder name. Do not overwrite an older project
   folder or database. Rename the new folder if that location already exists.
4. Open the extracted folder. It must contain `pyproject.toml`, `frontend`,
   `src`, `tests`, and `launch_windows.bat` directly inside it.

In Command Prompt:

```bat
cd /d "%USERPROFILE%\source\QueueLens"
dir pyproject.toml
```

If the file is not found, open the folder containing `pyproject.toml` in File
Explorer, copy its address, and use `cd /d "PASTE_THE_ACTUAL_FOLDER_PATH"`.
All following commands assume this project root, unless a step says otherwise.

## 4. Create the Python environment and install the app

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
python --version
python -m pip install --upgrade pip
python -m pip install -e ".[verify]"
python -m pip check
python -c "from importlib.metadata import version; print(version('queuelens'))"
```

Checkpoints: the prompt starts with `(.venv)`, Python is 3.12.x, `pip check`
reports no broken requirements, and the version is **0.4.0**. Installation needs
internet access. The editable install (`-e`) connects Python to this source tree.

## 5. Run the tests before starting the app

```bat
python -m unittest discover -s tests -v
```

The supplied release passed **88 tests in Linux**. Your Windows run should end
in `OK`. If it fails, keep the failing test names and traceback; that is evidence
to investigate, not a reason to remove tests or change dependency pins at random.

## 6. Start the backend and included dashboard

Still in the activated project-root terminal:

```bat
set "QUEUELENS_DB=%CD%\queuelens.sqlite3"
python examples\seed_dashboard.py
python -m queuelens.launch --host 127.0.0.1 --port 8000
```

The seed is a synthetic **baseline** review example. It is safe to rerun. The
launcher starts the API and scheduled worker together. Keep this terminal open.
Wait for Uvicorn to report that it is running on `http://127.0.0.1:8000` and that
application startup is complete.

Then enter these addresses in your browser:

- Dashboard: `http://127.0.0.1:8000/`
- Health check: `http://127.0.0.1:8000/health`
- Existing operational/research forms: `http://127.0.0.1:8000/tools`
- API documentation: `http://127.0.0.1:8000/docs`

The dashboard should show its dark theme, charts, table and a **demo** label.
Try its date range, search, sorting, pagination and theme switch. This displayed
demo is illustrative frontend data; it is not a scientific result from your
database.

## 7. Understand the baseline and live research workflow

**Baseline sample:** at `/tools`, use model `demo-v1`, batch `demo-block`,
single-batch mode and threshold 30%. Replay at UTC `2026-01-01T00:00` to inspect
pending reviews, and `2026-01-01T01:00` to inspect completed feedback.

**Research data:** the new dashboard's **Connect your API** button reads saved
research protocols. The baseline seed above does not create one. An empty live
view immediately after connecting is therefore expected.

For a first small research workflow, use the forms at `/tools`:

1. Import `examples\predictions.csv` through the prediction CSV form.
2. Open **Delay-sensitive research monitoring** and register a new protocol.
   Keep its conservative default response assumption; set the review budget to
   2 for the supplied two-prediction example.
3. Admit a cohort containing those two prediction IDs under their CSV model
   version. **Do this before importing their labels.**
4. Import the matching `examples\labels.csv` or complete the selected reviews
   through the review queue.
5. Keep the worker running. After the configured eligible look time, refresh the
   research forms to inspect its issued decision and replay it.
6. On the new dashboard, choose **Connect your API**, use that protocol ID (or
   leave it blank to select the most recently registered protocol), and connect.
   In a default local setup no API token is needed.
7. Set the dashboard date range to include the cohort's admission date. Open its
   details to see the saved interval, assumption and decision reason.

This is a two-item workflow check, not evidence about future model performance.
Read `docs\RESEARCH_ENGINE.md` before changing assumptions or interpreting bounds.
Old imported labels cannot be reused as if they were unknown at cohort admission.

Optional automated end-to-end research check, in a **second** activated terminal:

```bat
python examples\verify_research_live.py
```

It starts its own temporary server and database, checks the worker and replay,
then cleans up. It does **not** populate your persistent dashboard database.
Native Windows execution still needs to pass on your machine.

## 8. Install the optional River/ML tools

In a second Command Prompt, activate the same environment:

```bat
cd /d "%USERPROFILE%\source\QueueLens"
.venv\Scripts\activate.bat
python -m pip install -e ".[ml,verify]"
python -m pip check
python -c "import river, numpy, scipy; print('ML dependencies imported successfully')"
```

The ML extra enables River experiments and the ADWIN feature. It is separate from
the dashboard's base installation so a Windows scientific-package installation
failure can be investigated independently. If the command fails, retain the
first installation error. The included versions were verified in Linux, not on
your Windows installation. Do not claim the ML layer is installed until this
import check passes. Restart the app after installation.

## 9. Develop the frontend with automatic refresh

Keep the backend from step 6 running on port 8000. Open another Command Prompt:

```bat
cd /d "%USERPROFILE%\source\QueueLens\frontend"
npm ci
npm run typecheck
npm run build
npm run dev
```

Open the actual URL printed by Vite, normally
`http://127.0.0.1:5173/dashboard/`. Vite uses another port if 5173 is occupied.
The `/dashboard/` path matters. This development server proxies API requests to
the backend at `http://127.0.0.1:8000`.

Open the project in VS Code using **File > Open Folder**, or from a third
project-root terminal run `code .`.

Useful files:

| Change | File/folder |
| --- | --- |
| Colors, themes and global styles | `frontend/src/styles.css` |
| Page composition and app state | `frontend/src/App.tsx` |
| Reusable dashboard sections | `frontend/src/components/dashboard/` |
| shadcn/ui-style primitives | `frontend/src/components/ui/` |
| Illustrative demo data | `frontend/src/data/mock-data.ts` |
| API loader, types and runtime validation | `frontend/src/lib/` |
| Read-only live dashboard adapter | `src/queuelens/dashboard.py` |
| HTTP endpoints | `src/queuelens/api.py` |
| Research rules and assumptions | `docs/RESEARCH_ENGINE.md` |

Saving React/CSS edits refreshes Vite automatically. Restart the Python launcher
after Python edits; this launcher does not enable backend autoreload.

To put frontend changes into the Python-served dashboard, stop Vite with Ctrl+C,
then run in `frontend`:

```bat
npm run typecheck
npm run build
```

This writes assets into `src/queuelens/web/dashboard`. With the editable Python
installation they are served from this source tree. Refresh port 8000 with
Ctrl+F5. For a non-editable Python install, reinstall the project after rebuilding.

## 10. Put the project into your GitHub

These steps create a **new repository**. If you already have a repository with
commits, stop before `git init` and use that repository's clone/update workflow;
do not force-push over existing history.

1. Sign in at https://github.com/ and open https://github.com/new.
2. Name the repository `QueueLens` (or your chosen name) and select its visibility.
3. Leave **Add README**, **.gitignore** and **license** unchecked: this project
   already contains files, and the initial remote should be empty.
4. Create the repository. Copy its **HTTPS** URL, for example
   `https://github.com/YOUR_USERNAME/QueueLens.git`.

Open a new Command Prompt in the project root. Replace the example name/email
and remote URL with yours:

```bat
cd /d "%USERPROFILE%\source\QueueLens"
git init
git branch -M main
git config user.name "YOUR NAME"
git config user.email "YOUR GITHUB COMMIT EMAIL"
git add .
git status --short
git diff --cached --stat
```

Review the staged list before committing. It should include source, tests,
configuration, `frontend/package-lock.json`, docs, and the compiled dashboard.
It should **not** include `.venv`, `frontend/node_modules`, local databases or
`.env.local`. The included `.gitignore` handles these untracked local files.
It does not remove files already tracked by a pre-existing repository.

Then:

```bat
git commit -m "Add QueueLens research engine and React dashboard"
git remote add origin https://github.com/YOUR_USERNAME/QueueLens.git
git remote -v
git push -u origin main
```

Replace `YOUR_USERNAME` in that command. Git for Windows normally opens browser
authentication through Git Credential Manager; sign in there. GitHub account
passwords are not accepted as Git HTTPS passwords. Never paste a token into this
chat, a source file or the remote URL.

Refresh the GitHub repository. Confirm `src`, `frontend`, `tests`, docs and
`pyproject.toml` are present. The existing GitHub Actions workflow should run
Linux checks after the push; inspect its **Actions** tab. A push is not proof
those checks passed. No repository has been created or pushed by this chat.

If `origin already exists`, run `git remote -v` first. Only if it points to the
wrong repository, correct it using `git remote set-url origin YOUR_HTTPS_URL`.
If a push is rejected because the remote contains commits, do not force-push;
the histories need review before integration.

## 11. Your normal daily workflow

Start the backend in a fresh terminal:

```bat
cd /d "%USERPROFILE%\source\QueueLens"
.venv\Scripts\activate.bat
python -m queuelens.launch --host 127.0.0.1 --port 8000
```

For frontend work, also open a second terminal:

```bat
cd /d "%USERPROFILE%\source\QueueLens\frontend"
npm run dev
```

After making changes, stop the appropriate dev server to use that terminal and
run these checks. In `frontend`:

```bat
npm run typecheck
npm run build
```

In a project-root terminal with `.venv` activated:

```bat
python -m unittest discover -s tests -v
git status
git add .
git diff --cached --stat
git commit -m "Describe the change you made"
git push
```

You do not need a new ZIP, `git init`, or `npm ci` for every source edit. Run
`npm ci` when installing a fresh clone or after a dependency lockfile update.
Install changed Python dependencies when needed. Stop each server using Ctrl+C.
Do not delete or re-seed your working database as a normal update step.

## 12. Troubleshooting

| Symptom | What to do |
| --- | --- |
| Browser says connection refused | Check that the backend terminal is still running and startup succeeded. Start it before opening port 8000. |
| `py -3.12` cannot find Python | Install the 3.12 Windows interpreter and launcher, then open a new Command Prompt. |
| `pip` is not recognized | Use `python -m pip` after activating `.venv`. |
| `No module named queuelens` | Activate the correct environment, check the root contains `pyproject.toml`, and rerun `python -m pip install -e ".[verify]"`. |
| Port 8000 is already in use / WinError 10048 | Stop your other QueueLens server with Ctrl+C, or launch with `--port 8001` and browse port 8001. |
| Vite live API fails with backend on 8001 | In `frontend`, copy `env.example` to `.env.local`, set `VITE_API_PROXY=http://127.0.0.1:8001`, and restart Vite. |
| npm commands are not recognized | Install Node.js including npm, then open a new Command Prompt. |
| PowerShell blocks npm.ps1 | These instructions use Command Prompt. Switch to it rather than weakening PowerShell policy. |
| pip cannot find a pinned dependency | Keep its exact error and `python --version`; check internet/index access. Do not silently substitute versions. |
| Live dashboard is empty | The initial modern dashboard is a demo. Create a research protocol/cohort and choose an admission-date range containing it. The baseline seed is separate. |
| API returns 401 | If you set `QUEUELENS_API_TOKEN`, enter the same token in the connection form. Default local setup does not set one. |
| Git says nothing to commit | Your files already match the last commit. There is no new change to save. |
| Git says repository not found | Check the HTTPS remote URL and browser account access to that repository. |

The database `queuelens.sqlite3` stays on your computer and is excluded from Git.
Stop QueueLens before copying it for backup. A fresh Git clone includes the app
and illustrative demo, not your local research data or installed dependencies.

## Completion checklist

- [ ] Correct Python environment is active; installation and `pip check` pass.
- [ ] Python tests pass on this Windows machine.
- [ ] Backend health endpoint responds and dashboard opens on port 8000.
- [ ] Operational tools and API docs open.
- [ ] Optional ML imports pass if you need River/ADWIN.
- [ ] React typecheck/build pass; Vite opens for editing.
- [ ] Live data is connected to a saved research protocol if required.
- [ ] GitHub contains the source and build files, excluding local data/secrets.
- [ ] GitHub Actions results are checked after pushing.

Only mark items after observing them on your own machine. Cloud verification
cannot certify that your laptop's installation, network or GitHub push succeeded.
