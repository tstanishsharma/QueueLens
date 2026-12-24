# QueueLens source-release audit

## Scope and provenance

Input was `/workspace/QueueLens.zip`, SHA-256
`53fe60d0f7d05264737b3c49ec0a476ab9da4dc4943170c5cb64130f832d6e3e`.
The ZIP was extracted into a separate checkout, `/workspace/QueueLens-audit`.
The original ZIP and `/workspace/Flagship` were preserved. All 115 original
members were read and hashed. Every JSON and CSV was parsed, including historical
run artifacts. Executable source, tests, configuration and current documentation
were reviewed. The older proposal documents and HTML report were screened as
historical proposals, not treated as executable specifications or evidence.
`file-inventory.json` records each original file, hash, size and data structure.

The original 16 tests passed. API integration, a real local API/worker process,
and the authenticated Chromium dashboard also ran. Passing these checks did not
establish statistical validity. Additional adversarial regressions exposed the
failures below. This is a concrete audit of identified defects, not a promise
that a finite inspection has found every possible defect.

## What really executes

SQLite predictions and labels persist, duplicate writes are checked, batch
imports roll back atomically, audit draws are persisted, pending counts change
as labels arrive, the scheduler saves decisions, and the queue supports capacity,
leases, retries and completion. The FastAPI dashboard uses those endpoints.
These paths are not mocked. River supplies the optional models and ADWIN.

The seeded dashboard deliberately gives every prediction probability 0.1 and
every selected label 1. It is a deterministic synthetic alarm demonstration,
not a learned classifier. The dashboard does not train a model. The separate
River learning example consumes reviewed labels, keeps model state only in RAM,
and uses a hardcoded 2,000-example warm-up, 1,000 predictions, 200 reviews and
an abrupt label reversal. Those are simulator settings, not real operational
measurements. It has poor adaptation in the saved experiment.

The so-called adaptive allocator is a history-informed greedy stratum quota
heuristic. Its smoothed returned-error and return fractions are not a fitted
survival model. Outcome-dependent return can bias that history. Honest sampling
within its frozen quotas still supports the complete-sample design estimator,
but the scores have no fastest-decision or optimality guarantee.

There is no censoring likelihood, identifiable outcome-dependent delay
correction, continuous new-window confidence process, automatic causal incident
attribution, real reviewer integration, production retraining or production
service validation in the original package.

## Reproduced defects and repairs

1. **Backdated ingestion changed historical operational decisions.** The event
   log stored supplied event/arrival times only. A delayed worker could use a
   label imported after its check time. Added server `recorded_at` clocks and an
   explicit `knowledge_as_of` cutoff. Scheduled checks now enforce both clocks.
   Retrospective event-time replay remains available and is labelled explicitly.
   Old ingestion times cannot be recovered: migration marks old rows visible at
   migration time, not at an invented historical time.

2. **Already known outcomes could influence a new draw.** A label stored with a
   future arrival timestamp passed the visible-label check. Both regular and
   adaptive draw creation now reject any already-ingested target label,
   irrespective of its claimed arrival. Existing identical draw retries remain
   idempotent. This cannot detect labels known outside the system or deliberate
   seed searching by a human who knows the outcomes.

3. **Plans did not actually freeze populations.** A plan could name nonexistent
   batches, whose membership could be chosen later. New plans require every
   target batch to exist, before any target label is ingested. Registration also
   rejects overlapping populations, checks before request times, empty draws,
   unsupported sampling policies, unequal KL fractions and reused streams.
   Unfinished legacy plans lack this contract and are blocked. Saved legacy
   results remain historical artifacts, not retroactively certified results.

4. **Label revisions changed the fixed-outcome confidence target.** Repeated
   pending-bound arguments cover one immutable eventual loss vector. Silently
   substituting corrected outcomes breaks that interpretation. Revisions remain
   available for data history, but baseline inference refuses a selected revised
   label. A later research protocol must explicitly resolve the target and
   invalidate/restart affected certificates. This is a fail-closed repair,
   not a new uncertainty model for incorrect human labels.

5. **Revision numbers could contradict arrival order.** Now higher revisions
   must have strictly later arrival times. Consistent out-of-order ingestion is
   supported, with atomic rollback for an inconsistent batch.

6. **Stratification could persist zero inclusion support.** A budget smaller
   than the number of nonempty strata could produce an unusable saved batch.
   It is rejected before persistence. The caller can choose uniform sampling.
   Zero, boolean and fractional persisted budgets are also rejected.

7. **Direct estimator calls could double-count overlapping populations.** API
   checks did not protect library users, and diagnostics checked only selected
   IDs. The mathematical rolling and diagnostic layers now reject overlapping
   population membership. Historical toy scripts reused IDs across blocks and
   were updated to produce globally distinct IDs; their old result artifacts
   are retained only as legacy development records.

8. **Rolling concentration assumed populations independent of all review
   draws.** That is unjustified when earlier reviews update the later predictor.
   The default now combines simultaneous per-block intervals by a union bound.
   Each population must be fixed before its own fresh honest draw. The earlier
   tighter pooled calculation is retained only through the explicit
   `assume_fixed_independent=True` library contract. It remains inappropriate
   for review-trained future populations. Distinct seeds alone never prove
   independence, and fixed-seed code does not prevent adversarial seed choice.

9. **Direct inference accepted invalid labels/probabilities.** API validation
   did not protect mathematical library calls. Nonfinite/out-of-range scores
   and noninteger/nonbinary labels are now rejected. Direct storage also rejects
   non-object features/non-string IDs, and sampling rejects ambiguous class/seed
   types rather than persisting an inconsistent stratum specification. Small floating-point
   overshoots in completion sums are bounded to the unit interval.

10. **A threshold tolerance could return a false within-limit result.** A census
    rate just above a threshold could satisfy the old `threshold + 1e-12`
    comparison. Threshold classification now uses the actual ordered endpoints.

11. **Append-only storage was an application convention.** Predictions, labels,
    audit designs, plans and saved results now have SQLite update/delete guards.
    These protect normal SQL access, not an administrator capable of dropping
    triggers or replacing the database. This is not yet a complete append-only
    event ledger for every exploratory decision, model and queue transition.

12. **Chunked replay had no consistent read snapshot.** Selected-ID chunks now
    share one SQLite read transaction. A concurrent insertion cannot appear
    halfway through one returned population. Caller-owned transactions are
    preserved.

13. **Queue completion raced external label ingestion.** Identical external
    outcomes now complete a valid leased job without a duplicate timestamp
    conflict. Conflicting outcomes still fail. Externally labelled failed jobs
    also reconcile to done. Queue status remains mutable operational state,
    not a historical statistical ledger.

14. **Check index validation happened after the cached lookup.** Noninteger and
    negative indices are rejected before accessing cached results.

15. **Request limits applied after body parsing.** Incoming body bytes, including
    chunked bodies, are now limited to 6 MB before JSON/CSV parsing. CSV keeps its
    5 MB and 10,000-row limits. Composite API/plan windows are capped at 10,000
    predictions before replay. This does not establish a global RSS/disk bound.

16. **The UI could show evidence from an older query.** Query edits invalidate
    displayed decisions/evidence; a generation guard prevents an older in-flight
    decision from rendering over changed inputs. Browser regression checks query
    invalidation. Completed scheduled decisions now retain input and source
    fingerprints, along with their operational cutoff and explicit scope.

17. **The release packager could include runtime data or secrets.** It only
    excluded one database extension and `.env`. It now excludes extensionless
    SQLite databases by their signature, common DB/journal files, `.env` variants,
    private-key files and linked files, and supports an explicit output path.
    This is not a substitute for reviewing arbitrary user content before release.

The added tests are in `tests/test_audit_regressions.py` and
`tests/test_audit_operations.py`. Existing integration/browser/live fixtures were
updated to create actual populations before registering plans; they no longer
exercise the old invalid placeholder-plan contract. `regressions-before.txt`
and `operations-before.txt` preserve failures before their respective repairs.

## Statistical conclusions that must remain qualified

Observed labels must be accurate adjudicated outcomes. The baseline has no
model for reviewer mistakes, and passing validation cannot establish label truth.

The complete-sample Horvitz–Thompson estimator is design-unbiased for fixed
binary losses under the recorded SRS stratum design and positive support. Its
standard error is a sampling variance estimate after complete selected feedback,
not a confidence interval and not a correction for return bias.

Pending lower/upper estimates cover possible completed sample estimates.
Adding the conservative sampling radius bounds population error under the
sampling contract. Arbitrary outcome-dependent delay does not invalidate this
completion envelope. It can keep the interval very wide. Returned-only error
is descriptive and can be biased. The mean latency among returned labels is
also a selected, right-truncated summary; it is not an estimate of unconditional
review completion time. It includes prediction-to-request time.

Revisiting the SAME fixed population and draw at different pending times is
covered by the same immutable complete-sample event. That fact does not license
unlimited new windows, thresholds tied to new populations, plans, resampling or
revision targets at the same nominal allowance. The scheduler controls one
registered finite family only. Extra plans have extra error budgets. The API/UI
now state this scope. A new anytime protocol across successive cohorts remains
Phase 2 work, rather than an unearned claim attached to the baseline.

ADWIN describes changes in arrival-ordered returned-review error. A shift in
selection, delay, labels or predictor can change that series. Its delta is not
a global false-alarm budget for QueueLens incidents. No causal distinction
between model failure and feedback failure follows from those observations.

## Engineering boundaries remaining after the repairs

The local service has one optional shared token. It has no tenant isolation,
TLS termination, reviewer-specific authorization, token rotation service,
retention enforcement, backup/restore verification, ingress rate limiting,
production load tests or native Windows execution evidence. SQLite is a
single-writer system with finite lock waits; contention can still surface as a
service error. Failed review jobs are retained and can leave labels permanently
pending. Deadline ordering is not a demonstrated optimal scheduler.

Dependency resolution summaries establish wheel availability only. The base
container omits optional River/ML dependencies. CI configuration is not a record
of GitHub execution. Earlier packaging omitted source workspaces belonging to
historical runs, so run metadata alone cannot reconstruct those runs completely.
Historical results must not be represented as regenerated using this repair.

These deployment/integration limits are not patched by inventing infrastructure
or claiming that tests prove production readiness. The new research mechanism,
full decision ledger, survivor model, four switches and attack simulator are
explicitly deferred to the approved build phase.
