# QueueLens · Engineering and research blueprint

**Estimate when a deployed classifier is failing even when reviewers label only a small, delayed sample of predictions.**

A review team prioritizes uncertain predictions. The error rate among returned reviews jumps. Did the classifier deteriorate, did the selection policy change, or did one group wait longer? Resetting a model on that evidence may waste training resources. Build a simulator and a shadow monitor that can say “insufficient evidence” and explain why. The target is the error of all predictions in an event-time window for one frozen model version.

## Evidence you can reproduce today

[River code](https://github.com/online-ml/river) · [JMLR paper](https://www.jmlr.org/papers/v22/20-1380.html) · [GAIA, Online Machine Learning With RiverML by Max Halford](https://www.youtube.com/watch?v=nzFTmJnIakk). The talk is a metadata-verified lead only. [Progressive evaluation](https://riverml.xyz/latest/api/evaluate/progressive-val-score/) and [question and answer simulation](https://riverml.xyz/latest/api/stream/simulate-qa/) already model delays. Keep River streams, scaling, incremental logistic regression and ADWIN. Implement your own selection logging, return process, mature-window estimation, audit replay, uncertainty reporting and incident evaluation. Benchmark against the unmodified APIs where comparable.

Use Python 3.12 on an 8 GB CPU laptop, 2 GB free for initial work. Run inside the extracted folder.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export RIVER_DATA="$PWD/local-data"
python pilot.py > replay.csv
python audit.py > estimates.csv
diff -u pilot.csv replay.csv
diff -u audit.csv estimates.csv
```

The first run downloads [Elec2](https://riverml.xyz/latest/api/datasets/Elec2/) from [the archive](https://maxhalford.github.io/files/datasets/electricity.zip). Extracted CSV SHA-256 was c10a416790ef8ab96089e5adfd2febb7c9cec72bd80dfecb2342f2283b86b88a. Do not redistribute it without confirming rights. [SEA](https://github.com/online-ml/river/blob/main/river/datasets/synth/sea.py) is generated locally. For a second generator use [Sine](https://github.com/online-ml/river/blob/main/river/datasets/synth/sine.py). No model weights needed.

Both scripts train a scaler and logistic regression on the first 2,000 rows and freeze them for 10,000 more. For SEA seed 77 the simulator reverses all labels halfway through evaluation. This is deliberately extreme. The slow condition changes the delay from 20 to 400 event ticks for predicted positives in the second half. The simulator knows truth. The monitor receives it only after the scheduled time.

- **pilot.py** samples 2 of 20 and feeds returned binary errors in arrival order to ADWIN with clock 1. Ten random selection seeds on the same SEA stream gave median first post-change alarm offsets of **139 events with constant delay and 419 with selective slowdown**. The offset uses zero-based event indices relative to 5,000. This includes review and batching time. No right-tail drain. See [all runs](pilot.csv).
- **audit.py** separately samples 10 of 100, compares uniform, smallest margin and approximately balanced predicted-class strata. Eight overlapping windows of 1,000 predictions start at evaluation index 5,000 and move by 500. Mean absolute error of the window error estimate below, averaged over ten randomizations or one deterministic margin run. See [all runs](audit.csv).

|Slow condition|Uniform wait 100 / 400|Margin wait 100 / 400|Stratified wait 100 / 400|
|---|---|---|---|
|SEA|0.01019 / 0.00860|0.10048 / 0.11362|0.01067 / 0.00906|
|Elec2|0.04360 / 0.04360|0.49325 / 0.49325|0.03525 / 0.03525|

**Uniform sampling beat the stratified variant on SEA.** Elec2 had zero predicted positives in the second half, so the delay intervention was inactive. Its sampled windows can still differ because earlier sampling changes the random number sequence. Do not claim a stratification benefit on that evidence. Check feature ranges, temporal shift and scaler behavior before treating this as a realistic predictor. Margin sampling concentrates on a different population. Its large discrepancy is a warning about estimation, not a verdict on active learning. No independent-stream significance test, production trace or new detector is demonstrated. These scripts are starter code supplied with the report. Document their provenance and VIT’s AI-use rules.

## Proposed system

```mermaid
flowchart LR
  A[Ordered stream] --> B[Frozen River predictor]
  B --> C[Prediction log]
  C --> D[Randomized audit allocator]
  D --> E[Reviewer queue]
  E --> F[Idempotent label join]
  C --> G[Event time cohorts]
  F --> G
  G --> H[Risk estimate and missing bounds]
  H --> I[Alarm or abstain]
  I --> J[FastAPI and replay UI]
  A --> K[Sealed evaluator]
  I --> K
```

### Statistical contract

1. Preserve source order and immutable IDs. Store event time and ingestion time separately. Validate finite numeric features, record missing indicators and fit imputation and normalization on warm-up only. Exclude target-derived fields. Log predicted probability, threshold and version before any review. Use a rolling majority and persistence baseline to catch temporal shortcuts. In a later experiment replace the classifier with a Hoeffding tree. Keep online adaptation separate from monitoring.
2. In each 100-event block stratify by predicted class. Allocate ten slots with at least one per nonempty stratum and never more than the stratum size. Draw uniformly without replacement. For stratum h record inclusion probability π = n_h/N_h. Never estimate population error from deterministic top-k without a randomized reserve. Watch small strata, excessive weights and missing support.
3. For a complete cohort of N events with all sampled labels returned, estimate loss as **Σ(sampled error / π) / N**. Conditional on fixed predictions and errors, each selected term has expectation equal to its population error. For independent block draws estimate variance by summing N_h²(1−n_h/N_h)s_h²/n_h across block-strata and dividing by N². A singleton non-census sample cannot estimate its own variance. Enforce larger quotas or return an uncertainty warning.
4. For incomplete cohorts compute lower and upper *eventual sample-estimate* bounds by assigning pending losses 0 and 1. They do not bound true population error without sampling uncertainty. The early pilot instead normalizes by returned weight and is deliberately vulnerable to censoring. Never treat missing reviews as correct. If no return guarantee exists, track expiration and partial identification. Model-based inverse return weights require positive return probabilities and credible conditional independence. Test violations explicitly.
5. Compare completed-window risk with a frozen validation reference plus a predeclared practical margin. Prototype a conservative alarm when the lower pending bound exceeds the reference plus a calibrated buffer for two windows. Otherwise flag backlog if bounds straddle the decision boundary. Tune persistence and buffer on stationary validation streams to target a common false alarm rate. A rolling threshold has no automatic sequential guarantee. ADWIN on raw returned losses is a comparator. Do not feed unbounded inverse weights to a bounded-loss detector.
6. Main extension after the pilot is a **review allocation that accounts for pending uncertainty**. Reserve a minimum quota in each group. Distribute remaining seats greedily by estimated marginal variance reduction N_h² s_h²/[n_h(n_h+1)] times estimated probability of return before the decision horizon. Estimate variance and return rates from past completed blocks only, smooth with a prior, log allocations before drawing. Compare with pure variance allocation, fixed quotas and uniform. This heuristic may starve slow groups, so audit per-group coverage and worst-group error. Its originality is unproven.

### Service and data contracts

Use a single Python worker, SQLite WAL, Pydantic, FastAPI, pytest, Hypothesis, DuckDB over Parquet for analysis and Streamlit for replay. Keep raw labels outside the monitor until due. Introduce PostgreSQL and a partitioned queue only after contention measurements. Add experiment tools in a separate locked environment.

|Table|Key and minimum fields|
|---|---|
|predictions|version + event_id, event_ts, ingest_ts, score, class, feature_schema_hash|
|audits|version + event_id FK, block, stratum, policy, seed, pi, request_ts, deadline|
|labels|version + event_id FK, arrival_ts, value, revision, payload_hash|
|windows|version + policy + cutoff + revision, N, reviewed, pending, risk, lower, upper, alarm|
|runs|run_id, source_hash, code_sha, config_hash, seed, environment, artifact_uri|

Index by version and event time and by due time. Namespace replay tables by run ID. Write decision and audit together in a transaction. Append corrections to a revision log. Persist watermark, detector state and last committed offset for deterministic replay. Reject conflicting duplicate labels until reconciled. Use UTC in deployment and integer ticks in simulation.

- POST /v1/predictions accepts version, event_id, timestamp and probability. Return 201 or the existing receipt for identical retry. Reject invalid probability with 422 and conflicting ID with 409.
- POST /v1/labels accepts ID, version, arrival_ts, value and revision. Quarantine unknown IDs. GET /v1/windows?version=v1&as_of=6000 returns only data available then, sample coverage and decision reason. POST /v1/replays accepts a validated preset and seed for local use. GET /health reports queue lag and worker status.
- UI shows model error, returned-review error and pending weight on synchronized axes. Show oracle only in explicitly marked simulation mode. Controls switch delay, selection and true change independently. Pause at an alarm to inspect its supporting cohort.
- Structure the repository around src/queuelens/{streams,model,sampling,queue,estimation,alarms,storage,api}, ui/, configs/, tests/{unit,property,replay}, experiments/, docs/, LICENSES/ and a data manifest. Keep customer records, environment secrets and checkpoints out of Git.
- Package a non-root Docker image with pinned dependencies. Bind locally. For a private demo require authentication, TLS, per-user authorization and retention controls. Log no raw sensitive features. Run CI with synthetic fixtures and no external service. Track hashes, seed lists, failed runs and timings in local MLflow or JSON manifests. Budget ₹0 compute, ₹0 APIs, ₹0 local deployment, optional ₹500 storage and ₹1,000 short demo hosting. No GPU purchase.

### Evaluation gate

Use separate development and untouched generator seeds. Cross no change, abrupt and gradual loss changes with stable, group-specific and outcome-dependent delays. Include congestion alone, covariate shift without loss change, disappearing strata and never-returned reviews. Use 1%, 5%, 10% and 20% budgets, increasing block size or merging strata to keep inclusion positive. Start at 10%. Compare equal requests and additionally show equal completed reviews. A fully labeled oracle is a diagnostic ceiling.

Primary outcome is false alarms per 10,000 events on delay-only streams. Require detection probability within a predeclared tolerance of uniform sampling on real changes. Start with a proposed five percentage point tolerance and revisit using validation power calculations before freezing. Also report restricted mean time to detection at 2,000 events counting misses at the horizon, recall within the horizon, risk MAE, abstention share, pending count, bytes and p95 processing latency. Match one alarm per change and use a fixed cooldown. Report arrival-time and event-time results separately. Never silently discard misses or win by always abstaining.

Start with 30 paired independent synthetic stream seeds per condition, establish variance and size the final study before holdout. Bootstrap paired differences by whole stream, stratify by change type, and show intervals and effect sizes. Elec2 provides descriptive replay only. Ablate sampling, weighting, maturity, return forecast and persistence separately. If a fixed wait or uniform sampling dominates, publish a careful failure map and stop claiming algorithmic gains.

## Twelve weeks · 12–15 hours per week solo

|Week|Learn and implement|Deliverable and pass condition|
|---|---|---|
|1|Read River evaluation and ADWIN. Rebuild the environment and document licenses.|Replay both CSVs, verify checksum and explain deviations.|
|2|Study temporal leakage and class collapse. Add Sine and a second classifier.|Plot scores by period, assert future labels cannot change past predictions, demonstrate both delay groups have support on controlled data.|
|3|Study event clocks. Implement queue and immutable log.|Fixture with simultaneous, late, duplicate and unknown IDs. Restarts produce identical outputs.|
|4|Study stratified sampling. Implement allocator and full-return estimator.|Enumerate a tiny population to check expected estimate and exact budget. Include empty and singleton strata.|
|5|Study censoring. Implement pending bounds and abstention.|Exhaustively fill three pending labels. All completed estimates lie inside the recorded bounds.|
|6|Study detection delay. Build uniform, margin, fixed wait and ADWIN comparators.|Lock incident matching and cooldown tests. Demonstrate identical request counts.|
|7|Study resource allocation. Implement the return-aware heuristic.|Plot quotas by group and compare against variance alone. Test zero observed returns and prevent starvation.|
|8|Study statistical power. Pilot the factorial grid and review with faculty.|Freeze seed split, estimand, miss horizon, tolerance and compute cap in a dated protocol.|
|9|Run untouched experiments and ablations.|Produce a complete run manifest with failure reasons and paired intervals. No retuning on test.|
|10|Study transactional APIs. Implement the SQLite worker and read-only replay view.|Contract tests verify conflict handling and time-travel queries. Measure p95 versus replay speed.|
|11|Study operations. Containerize and rehearse a backlog-only incident.|Fresh-machine smoke test, crash recovery and check for private data in artifacts.|
|12|Study research communication. Write results, limitations and contribution ledger.|Independent rerun of one figure, five-minute demo, faculty sign-off on attribution and IP review before release.|

**Team of three.** A owns stream generation, predictor validity and sampling theory. B owns queue, storage, API, crash recovery and profiling. C owns independent oracle, experimental design, confidence intervals and replay UI. Rotate code review. C tests A’s estimator without importing its implementation. B and A jointly define timestamp contracts in week 2.

**Solo.** Keep two generators and Elec2, one frozen predictor plus a sanity comparator, JSON logs and one local SQLite worker. Cut public hosting, distributed queues and retraining. If behind by week 6 keep the fixed policy comparison and postpone the adaptive allocator. Months 4–6 should add an independent real delay trace, a second lab replication and sensitivity to missing outcomes. No autonomous retraining until monitoring errors are understood.
