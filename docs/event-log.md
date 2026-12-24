> Audit update: this document describes the original baseline. The authoritative
> corrections, two-clock replay contract, conservative rolling default and
> remaining assumptions are in `audit/PHASE_0_AUDIT.md`. Phase 2 is unbuilt.

# Event log, first independent QueueLens component

`src/queuelens/eventlog.py` records immutable model predictions and append-only
label revisions. Prediction identity is `(model_version, event_id)`. Retried
identical requests are harmless. Reusing an ID with different contents raises
`EventConflict`. Labels cannot be recorded before a matching prediction exists.

`EventLog.replay(version, as_of)` returns only predictions made by `as_of` and
the latest label revision whose **arrival time** is no later than `as_of`. This
supports point-in-time replay without exposing labels early. Timestamps must be
timezone-aware. Labels are binary for this first milestone. The module is a
local research prototype, not yet a network service or a privacy-reviewed
production database.

Run the demonstration from the project folder with Python 3.12 or a compatible
Python version:

```powershell
$env:PYTHONPATH = "src"
python examples/eventlog_demo.py
```

Expected behavior: no label immediately after prediction, no label before its
arrival, and label `1` visible at or after its arrival timestamp.

Next module: randomized audit allocation with explicit inclusion probabilities.

## Audit allocation

`src/queuelens/sampling.py` adds two deterministic-by-seed policies. `uniform`
selects a simple random sample from the block. `balanced_prediction` stratifies
on the predicted class, gives each nonempty class one sample if the budget
allows, then fills remaining slots in the least-sampled class. Each returned
selection includes its exact design probability `n_h / N_h`. The allocator
never accepts labels as input. Run its example with:

```powershell
$env:PYTHONPATH = "src"
python examples/sampling_demo.py
```

The balanced policy is a baseline for research, not a claimed improvement.
If a block has a rare predicted class and too few review slots, the design
probability can be zero for a stratum. A population-wide estimate then requires
an explicit support warning or a policy change. Persisting these selections in
the event database and implementing the risk estimator are the next steps.
