# Phase 2/3 engineering status — QueueLens 0.3.0

## Implemented

The approved mechanism is operational in the existing package. It uses censored
arrival forecasts, outcome-dependent completion assumptions, latent-count
feasibility inversion, design-based uncertainty and persistent inverse-square
error spending. It reports a sensitivity frontier when supported, and retains
the arbitrary-delay completion envelope as the baseline/fallback.

Four immutable configuration switches independently control arrival forecasting,
delay correction, anytime issuance and decision-based acquisition. Review selection
correction is always retained. All 16 combinations are tested. The acquisition
search records its candidates/objective, uses exact all-candidate inclusion
probabilities, merges strata for a one-review budget, and reserves admission and
budget atomically with the existing review queue. A flat acquisition objective
uses proportional tie-breaking rather than arbitrary stratum starvation. Asserted
rate models, when supplied, are used consistently in advisory rollout. There is
no global optimal-allocation claim.

Server receipt times, fixed look cutoffs and ledger watermarks enforce information
order. The worker skips missed grid looks without reallocating their allowance.
Family budgets/alpha do not reset across protocols, and cohort population members
cannot be recycled into a new research draw. Label corrections suspend current
use. Decision snapshots, source hashes, configs, forecasts, candidate draws and
queue/label events are recorded in an append-only hash-linked ledger. Replay
recomputes decisions and checks integrity; changed code requires its archived
version. Sealed-cohort aggregation and empty-window handling are also implemented.

The dashboard exposes all four switches and shows pending labels, error interval,
point-estimate basis when available, Gamma, probability-band source, assumptions,
decision reason, issued look, watermark and replay verification. Live telemetry is
kept distinct from the certificate's fixed cutoff. Both the new and legacy
workflows are verified.

## Automated verification

The final regression suite contains **84 tests**. It includes exact tiny-population
and missing-mask enumeration, sensitivity nesting, complete-census reduction,
positive selection support, zero budgets, censored forecasting, all switches,
clock rollback, already-known/future/backdated feedback, duplicate and out-of-order
labels, revisions, admission rollback, family resets, restart replay, ledger
mutation detection, deterministic oracle isolation, empty windows, aggregation,
numerical log-space spending and a false-model limitation test.

Live HTTP/worker checks pass for the baseline and research workflows. Authenticated
Chromium checks pass for the baseline, research registration/admission, certificate
fields, replay and a 390-pixel layout. The wheel and non-root container are checked
separately, as recorded in `research-verification.json`.

## Repeated simulation checks

These are synthetic implementation checks, not cross-dataset benchmarks or a
paper evaluation. Eleven prespecified scenario configurations produced **1,100
runs and 9,800 issued looks**. Under each scenario's declared valid assumptions,
there were zero observed runs with any interval exclusion, false alert or false
within-limit verdict. The per-scenario 100-run one-sided 95% Monte Carlo upper
endpoint for a zero-count event is about 2.95%. These are pointwise Monte Carlo
statements, not simultaneous bounds across scenarios or proof of universal validity.

**8,275 of 9,800 looks abstained.** Most small-budget cases were uninformative.
The two higher-budget control configurations produced 1,200 decisions without
abstention or observed validity failures. The additional adaptive-acquisition
checks produced 600 looks with 279 abstentions and no observed validity failures.
These checks establish non-vacuity in those controlled settings, not general
power, efficiency or superiority over another method.

Inputs, seeds, per-run outcomes and console records are retained. The first 1,000
runs used an archived pre-refinement acquisition implementation. The final 100
used the refined acquisition policy. Certificate mathematics and chronology were
unchanged. A subsequent change explicitly names the asserted rate-band assumption
in result metadata; it changes no interval or decision. See
`VALIDATION_PROVENANCE.md` for source custody and reproduction details.

## Deliberately retained failure

With an intentionally false completion-rate model, the first look reported
within-limit error with upper endpoint about **0.5%**, while the oracle error was
**78.33%**. Later looks detected incompatible assumptions, but that did not undo
the earlier false verdict. The counterexample is retained in
`false-assumption-counterexample.json` and reproduced by a limitation regression.
It is excluded from valid-assumption coverage counts and not disguised as a fixable
software bug or a successful guarantee.

This is a fundamental boundary: selective censored feedback cannot in general
identify the error rate without assumptions or new observations. The default
arbitrary-completion mode avoids relying on an asserted delay model. The tighter
mode can fail if conditional independence, probability bands, Gamma, label truth
or randomization assumptions are false. The software cannot diagnose every such
violation from observed feedback alone.

## Remaining scope

Independent mathematical review, broader inferential efficiency, real timestamp
validation, native Windows execution, and production security/load/retention
engineering remain unverified. Floating-point guards and tests are not a formal
machine-checked numerical proof. The ledger does not resist an administrator who
can rewrite its chain. Forecasts are advisory and may be biased or stale. Serial
queues/common outages require arbitrary-delay fallback unless a stronger response
contract is justified. Retained legacy exploratory endpoints remain outside the
new simultaneous protocol family.

This completes the authorized mechanism build and engineering attack pass. It
does not establish publication novelty, patentability or production readiness.
