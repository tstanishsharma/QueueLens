# QueueLens research-engine operation

This extends the audited baseline. The mechanism is a delay-sensitivity decision
certificate, implemented in `delay_certificate.py`. It is an engineering
implementation of the approved design, not a claim of first-ever research novelty.
The baseline dashboard/API is retained. New operational certificates use the
`/v1/research/` endpoints and the research panel.

## Start and operate

Install the package and use the existing `queuelens` launcher or Windows batch
file. The launcher runs the API and worker together. Import predictions using
the existing CSV or prediction endpoints. Do not import their labels before
admitting a research cohort.

Open **Delay-sensitive research monitoring** on the dashboard. Register a protocol
with its four switches, review budget, threshold, look spacing and assumptions.
The first protocol fixes the database family's alpha ceiling and total acquisition
budget. Later protocol versions share that ceiling; they do not reset it.
Configurations are immutable. Review cohorts must contain new, distinct saved
prediction IDs. The configured review budget is capped to the cohort population
when no explicit smaller budget is supplied.

Admit a cohort. The draw, candidate probabilities, forecast snapshot, budget
reservation, member registry and queue insertion commit together. Use the existing
review queue to claim and complete selected reviews, or ingest the selected
labels through the existing label endpoints. The worker issues decisions at
eligible deterministic grid cutoffs. Refresh the research panel to inspect them.
The displayed pending count belongs to the displayed look, not necessarily to
current live queue telemetry. Each decision can be replayed from the panel.

For a quick manual check, use the provided two-row prediction CSV, register a
protocol, admit those two IDs before importing their labels, then supply their
correct classes. That is a census of a two-prediction cohort, not evidence about
future production performance.

## API sequence

1. `POST /v1/research/protocols` with `protocol_id` and `config`.
2. `POST /v1/research/protocols/{pid}/cohorts` with `cohort_id`, `model_version`,
   `event_ids`, and optionally a smaller `budget`.
3. Use `/v1/reviews/claim` and `/complete`, or `/v1/labels` for feedback.
4. The existing worker automatically issues looks. A due look can also be
   requested through `POST /v1/research/protocols/{pid}/cohorts/{cid}/looks/{k}`.
5. `GET /v1/research/protocols/{pid}` returns configuration, budget and cohort
   certificate summaries. `GET /v1/research/decisions/{seq}/replay` checks ledger
   integrity and recomputes the saved decision.
6. `POST /v1/research/windows` takes a `cohorts` list of `{protocol_id,cohort_id}`
   references and a threshold. It logs a weighted union of simultaneous sealed-
   cohort bounds. Duplicate references are rejected. An empty list has no defined
   risk target and returns `empty_window`.

The optional existing bearer token protects these routes too. This remains a
local, single-access-level service with the deployment limits listed in the audit.

## What the four switches mean

- `arrival_model_enabled` fits an advisory discrete hazard forecast from completed
  and right-censored prior reviews. Off uses a declared constant forecast.
- `delay_correction_enabled` enables count inversion when the response contract
  supports it. Off uses the original arbitrary-delay completion envelope with
  design-based sampling uncertainty. Selection weights are never disabled.
- `anytime_enabled` reserves the version/cohort/look spending family. Off permits
  only `single_look_index` (default 1). Later observations cannot authorize a new
  unadjusted decision.
- `decision_allocation_enabled` searches fixed stratum quota vectors for predicted
  unresolved decision time. Off samples uniformly. Every candidate's marginal
  probability and selected status are recorded. A zero budget has explicit no-draw
  status and null probabilities, not an inverse-weight estimate with zero support.

## Assumptions that determine validity

The target is the finite error of the original predictions in sealed cohorts.
The monitor does not re-predict at label arrival and does not assert bounds on
open cohorts or future performance. Accurate adjudicated labels, honest
randomization and frozen pre-label designs are required. A recorded seed is for
reproducibility; it does not prevent an operator who already knows outcomes from
searching seeds. The software rejects already-ingested target labels and reused
research population members, but cannot detect information held outside it.

`response_contract="arbitrary"` is the safe default for serial queues, shared
outages or otherwise dependent completion. It uses the conservative completion
envelope even if the delay-correction switch is on. Including a load feature in
a forecast does not prove conditional independence.

`response_contract="conditionally_independent"` permits the response-count
Hoeffding bound. It assumes independent completion indicators within a selected
cohort at each fixed look, conditional on frozen history, selection and immutable
losses. Heterogeneous item probabilities are permitted. Independence across looks
or cohorts is not required by the union bound.

`gamma` bounds the ratio of average completion PROBABILITIES for incorrect and
correct predictions within a stratum, symmetrically. It is not an odds ratio and
is not estimated from missing labels. Null means no finite ratio restriction.
A Gamma frontier reports robustness of the threshold verdict to that assumption,
not the chance that the verdict is correct.

`completion_rates`, if supplied, is an externally asserted exponential completion
model, keyed by stratum or `"*"`, with `(correct_rate, incorrect_rate)` in inverse
seconds. It produces exact model-conditional probability bands at issued ages.
The fitted advisory forecast never supplies these certification bands. A wrong
asserted rate model can produce a wrong narrow interval; a retained adversarial
counterexample demonstrates this. The system detects some conflicts, not all
assumption violations. Incompatible feasible sets return `[0,1]` and
`assumption_conflict`, not a certified threshold decision.

A raw rate-corrected estimate is displayed only under the asserted model and
positivity. It may exceed one. With complete selected feedback, the ordinary
exact-design weighted estimate is available. Neither point display replaces the
interval decision rule. Corrected label revisions suspend current use of the
cohort; old decisions remain immutable historical records for replay.

## Continuous monitoring and replay

For a single database family, protocol version j receives
`alpha * 6/(pi^2*j^2)`. Cohort b receives the same inverse-square share of its
version allowance. Half covers the one complete-sample selection event. The
other half is split across strata, two outcome counts and deterministic age
looks using `6/(pi^2*k^2)`. The mathematical derivation is in the approved design.
This is intentionally conservative error spending, not a new betting theorem.

The worker may skip missed looks. It does not refund their allowance or replace
a fixed cutoff with a label-triggered time. It holds the last certificate between
looks. Restarted workers reuse saved issuance records. No new certified look is
permitted early or before a later already-issued look. Protocol changes use a new
reserved version and fresh cohort population, not silent resampling.

Prediction/label ingestion, protocol/admission decisions, queue transitions and
research decisions are appended to a sequenced hash-linked ledger. Cutoffs use
both declared event availability and server ingestion receipt times. Clock
rollback is rejected. This is a trusted single-host receipt-time contract, not a
distributed commit-time synchronization guarantee. Decision snapshots retain
counts, assumptions, source hashes, input digest, observed replay rows, watermarks
and issued times. Integrity checks detect edits unless an administrator rewrites
the chain; this is not administrator-resistant storage. Existing pre-ledger data
has only its conservatively migrated ingestion history.

Replay refuses changed implementation hashes. Keep the released source or wheel
when retaining a decision database. A seed alone is insufficient to reproduce an
old software version. Legacy exploratory endpoints retain their explicitly
qualified retrospective semantics; they are not automatically promoted into the
new simultaneous family.

## Simulator and engineering checks

`queuelens.simulator` keeps oracle outcomes and delayed event scheduling outside
the monitor. It controls error rarity, abrupt loss changes, delay distribution,
selection budget and feedback outages. Unit tests cover the four switches,
chronology, revisions, duplicate/out-of-order feedback, exact budget/positivity,
restart replay, immutable logs, empty windows and source/ledger integrity.

`audit/validate_research.py` and `audit/validate_informative.py` run repeated
synthetic validity checks. These are not cross-dataset benchmarks. Protocols and
seeds are saved before execution; per-run outcomes retain misses, wrong decisions,
intervals and abstentions. Run-level events mean ANY interval exclusion or ANY
wrong threshold verdict over a whole run. Monte Carlo intervals quantify sampling
uncertainty in those observed events, not proof beyond the stated model.

Low-budget runs can remain uninformative throughout. Increasing algorithmic
complexity does not manufacture information from absent feedback. The validation
record explicitly includes abstention, informative sample-size controls and a
false-assumption counterexample.
