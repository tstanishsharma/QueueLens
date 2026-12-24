# Validation source custody

The first 1,000 runs used `phase3-validated-source`, archived before refining the
acquisition tie-break. This is a complete importable source tree. The final 100
adaptive-acquisition runs used `adaptive-validated-source`, preserving the exact
inference/admission/acquisition hashes in `adaptive-protocol.json`. The latter
combines those recorded modules with unchanged supporting modules from the first
snapshot. The source is importable using PYTHONPATH set to the snapshot directory.

The acquisition refinement uses asserted completion rates in advisory rollout
when available, and proportional quotas to break flat objective ties. A regression
test prevents arbitrary stratum starvation on a flat objective. This did not tune
inference parameters to observed coverage. The underlying count inversion,
chronology and spending equations remained unchanged.

After these simulations, the current release enriched certificate metadata and
the dashboard to name asserted exponential probability bands explicitly. That
change does not alter interval endpoints or decisions. Unit, live HTTP/worker,
browser, wheel and container verification use the final release source. The
simulator CLI was added without changing simulation generation/estimation logic.

Per-scenario protocol JSON files save the settings and seeds before each run set.
Per-run JSONL retains all oracle errors, issued intervals, abstentions and wrong
verdicts. No invalid-assumption counterexample is pooled into valid-assumption
coverage. Historical pre-audit experiments are retained separately, not rerun or
represented as current-release evidence.
