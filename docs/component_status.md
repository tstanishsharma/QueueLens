> Audit update: this document describes the original baseline. The authoritative
> corrections, two-clock replay contract, conservative rolling default and
> remaining assumptions are in `audit/PHASE_0_AUDIT.md`. Phase 2 is unbuilt.

# Original component plan and current scope

| Planned component | Implemented scope | Remaining validation or deployment work |
|---|---|---|
| Online machine learning | River pipelines on SEA and Elec2 | More models and domains |
| Incremental training | Updates only after selected labels arrive in the learning experiment | Model checkpointing and live retraining operations |
| ADWIN | Benchmark and dashboard signal | Broader matched comparisons |
| Streaming datasets | SEA and chronological Elec2 replay | Real review timestamps |
| Delayed-label simulation | Arrival-time logging and queued feedback | Validate delay models against an operational source |
| Active learning | Review acquisition followed by selected-label updates | Establish adaptation quality beyond the negative reversal experiment |
| Budgeted verification | Uniform, stratified and history-weighted allocation | Broader independent evidence |
| Pending-feedback uncertainty | Weighted estimates, pending bounds and confidence rules | Independent mathematical review |
| Delay-aware incident decisions | Single-batch and uniform rolling rules | Better low-budget sensitivity |
| Review queue | Durable references, active capacity, deadlines, exclusive leases, retries and completion | Load tests, retention and hard total-resource budgets |
| Failure analysis | Risk, pending feedback and latency evidence, with unidentified cause where needed | Identification assumptions and labelled incident validation |
| Historical replay | Point-in-time predictions, labels and saved schedule decisions | Operational timestamp governance |
| Monitoring backend | Local API, worker, dashboard, optional shared token and container | Production tenant isolation, TLS operations, audit and scale testing |
| Research benchmark framework | Baselines, exact enumeration, recorded runs and paired development analysis | Confirmatory protocol and multiple real streams |

The engineering mechanisms in this release are implemented with known limits.
Scientific novelty, journal readiness and patent eligibility remain separate
evidence requirements. Review queue controls use established scheduling and
storage techniques. The source was developed with AI assistance in this session.
