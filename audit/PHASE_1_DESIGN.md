# Phase 1 design for approval

Historical approval packet. The user approved this design in the chat.
It is implemented in release 0.3.0, with implementation boundaries and evidence
in `PHASE_2_3_STATUS.md` and `../docs/RESEARCH_ENGINE.md`. The text below preserves
the approved assumptions and plan; it is not a new approval request.

## Literature check and contribution boundary

The broad proposal already exists in substantial parts. It is not defensible to
claim novelty for adding inverse-probability weights, a survival forecast,
active sampling or a confidence sequence to a dashboard.

Publisher/journal records and foundational methodological texts checked include:

- Zrnic and Candès, **Active Statistical Inference**, ICML 2024, PMLR 235,
  pp. 62993–63010. The publisher page and full arXiv text describe budgeted
  acquisition, inverse-propensity correction, online updating and sequential
  inference. https://proceedings.mlr.press/v235/zrnic24a.html
- Howard, Ramdas, McAuliffe and Sekhon, **Time-uniform, nonparametric,
  nonasymptotic confidence sequences**, Annals of Statistics 49(2), 2021,
  pp. 1055–1080, DOI 10.1214/20-AOS1991. Repeated monitoring and optional
  stopping are established topics. https://arxiv.org/abs/1810.08240
- Waudby-Smith and Ramdas, **Estimating means of bounded random variables by
  betting**. The retrieved full text covers bounded means and sampling without
  replacement. Its methods are prior work, not a QueueLens invention.
  https://arxiv.org/abs/2010.09686

Closely related additional texts were checked, with their publication status
kept distinct from the verified publisher records above:

- Podkopaev and Ramdas, **Tracking the risk of a deployed model and detecting
  harmful distribution shifts**. The full text studies sequential risk and
  delayed batches. https://arxiv.org/abs/2110.06177
- **Label-Efficient Monitoring of Classification Models via Stratified Importance
  Sampling**. Full-text discussion concerns fixed-budget metric estimation and
  imperfect proxies. https://arxiv.org/abs/2601.22326
- **Drift-to-Action Controllers: Budgeted Interventions with Online Risk
  Certificates**. Its full text explicitly combines delayed labels, active risk
  certification and constrained actions. Section D.7 discusses delayed
  supervision. Uniform request selection alone does not establish that an
  outcome-dependent returned subset is representative; the proof must be checked
  against the precise return process before adopting its guarantee.
  https://arxiv.org/abs/2603.08578
- **Pro-Active Inference**. Its full text addresses without-replacement
  acquisition and online ML updating. Adaptive allocation with known sampling
  probabilities is therefore already a closely occupied area.
  https://arxiv.org/abs/2610.34681

The search retrieved full HTML for these close texts and examined the method,
assumption and delay-related sections. It did not reproduce their implementations
or verify every theorem, publication venue or patent family. Search metadata and source hashes are saved in `literature-record.json`.
Raw retrievals and working access records remain separately under
`/workspace/QueueLens-research-evidence`; the release does not bundle full third-party papers. A search is evidence about overlap, not proof that no
one has studied the narrower proposal below.

### Proposed narrower mechanism

Implement a **delay-sensitivity decision certificate**. At each authorized look,
invert a joint selection-and-completion model over the unknown completed-sample
error count. Return an error interval and the largest allowed completion-rate
imbalance under which its threshold decision survives. Let that prospective
certificate, rather than a raw uncertainty score, guide the next cohort's budget.

The concrete object is a feasible set over latent error counts and outcome-specific
completion probabilities, together with a sensitivity frontier and exact replay
provenance. This is technically different from simply treating completed labels
as representative, plugging a fitted survival probability into a Wald interval,
or displaying a generic drift alarm. It is a candidate mechanism new to this
codebase. Its research novelty is **unverified**. The probability bounds and
sensitivity-analysis ingredients below are established ideas. If the requirement
is a provably first-ever algorithm, the current literature check cannot establish
that, and no honest approval packet should say otherwise.

## Target, filtration and clock contract

Seal a cohort b of N_b predictions before choosing its review draw. Its immutable
binary losses are Z_bi = 1{original predicted class differs from adjudicated label}.
The target is the finite-cohort error R_b = sum_i Z_bi / N_b, not future model risk
or the error among currently returned labels. Drift may change the next cohort.
It does not change the original saved prediction within a sealed cohort.

Let H_b be everything legitimately available before sampling. Stratification,
quotas, review policy, seeds and forecasts must be measurable with respect to
H_b and the current cohort's pre-label features. No current-cohort labels may
have been ingested before selection. Every cohort member has a positive marginal
selection probability, not just every selected member.

S_bi indicates selection. Request time tau_b is the actual atomic review
admission time, not a backdated display timestamp. D_bi is time from admission
until the label is legitimately available to the monitor. Availability requires
both the declared arrival time and server ingestion time. At age a,
A_bi(a) = 1{D_bi <= a}. Pending reviews are right-censored at age a. Failed,
expired or never-returned requests remain censored; they are never assigned zero
loss or removed from the denominator.

Operational estimates use an immutable ledger watermark and the issued look's
availability cutoff. Retrospective imported event-time views are labelled and
cannot be silently promoted to operational certificates.

## Why outcome-dependent delay is not automatically identifiable

Suppose at a deadline 10% of a population has returned incorrect outcomes,
40% has returned correct outcomes and 50% is pending. These observations agree
with both of the following completion models:

- Error 0.2, with completion probability 0.5 for both correct and incorrect items.
- Error 0.5, with completion probability 0.2 for incorrect items and 0.8 for correct items.

Both give returned-error mass 0.1 and returned-correct mass 0.4. Selection can be
perfectly randomized and still not distinguish them. A fitted survival model
cannot create the missing identifying information. Neither a point estimate nor
a narrow interval will be advertised as assumption-free in this setting.

## Part 1 — model arrival and censoring

Fit a discrete-time survival forecast for review completion. For a selected item
with completion in bin d, the likelihood contribution is

    product_{j<d} (1 - hazard_i(j)) * hazard_i(d).

For a still-pending item observed through bin c, it is

    product_{j<=c} (1 - hazard_i(j)).

Queue load, pre-label prediction features and elapsed request age may be forecast
covariates. Features must have availability timestamps. Later queue telemetry
cannot be inserted into an earlier forecast snapshot.

The first forecast can be a regularized discrete hazard histogram by frozen
pre-label stratum, including a tail mass for reviews that do not return within
the forecasting horizon. No arbitrary final-bin completion probability of one.
Censoring times and follow-up enter the training records. Returned-only average
latency is not the training target.

Outcome-specific survival can be learned from externally adjudicated calibration
cohorts with known losses and representative follow-up, subject to a transport
assumption. It cannot be naively learned by grouping only returned labels while
ignoring unknown losses among pending items. A joint latent-outcome likelihood
is possible, but does not remove non-identifiability; such a fit would remain a
forecast and would not certify its own correctness.

Forecasts guide allocation and optional point displays. Certification uses
explicitly assumed or known completion probability bands. An estimated band is
not accepted as a guaranteed band merely because a model reports it. A separately
proved calibration-band module would require its own error allocation.

## Part 2 — jointly account for selection and outcome-dependent completion

Use fixed-size stratified SRS. Freeze H nonempty strata with sizes N_h and quotas
1 <= n_h <= N_h, sum_h n_h = B. Each unit's probability is

    pi_i = n_h / N_h > 0.

Record pi for every candidate, plus selected/not-selected status and stratum.
Sampling must be fresh and honest. A reproducibility seed is not permission to
search seeds after learning outcomes.

### Identified point-estimation mode

If the true conditional completion probabilities G_i(a | Z_i=1,H_b,S) are known,
positive, and apply to the actual selection/service design, then

    Rhat_b(a) = (1/N_b) sum_i S_i A_i(a) Z_i / (pi_i G_i(a | Z_i=1,H_b,S)).

Taking expectation over completion conditional on the draw cancels G_i; taking
expectation over the honest draw cancels pi_i. Thus E[Rhat_b(a)] = R_b. This
requires the supplied G to be the true probability under the real service
process, not a fitted value treated as truth. In the finite-population proof,
this probability is conditional on the immutable full loss vector. Writing it
as a function of only the item's own loss requires a known mechanism that makes
other hidden losses irrelevant after the declared history/service variables.
A serial queue driven by other unobserved outcomes does not meet that condition
merely because an item-wise forecast is available. No independence between Z and D
is assumed. The weighting uses the error-specific completion probability.

This estimator can exceed one. Preserve its raw value and label any clipped
visualization as clipped. Threshold decisions use the certificate, not a clipped
point estimate or a returned-only ratio. If positivity fails or G is unidentified,
report an identification interval instead of an allegedly unbiased point.

### Partial-identification mode and response-count inversion

For one selected stratum, define

    m = total eventual errors among its n selected items (unknown integer),
    K1(a) = returned errors,   K0(a) = returned correct outcomes.

Logical feasibility requires K1 <= m <= n-K0. Let g1 and g0 be the average
conditional completion probabilities among the selected error and correct
subsets at the issued age. Allow unequal probabilities across individual items.
If a subset is empty its mean is a nuisance value in [0,1].

Specify the sensitivity assumption using COMPLETION-PROBABILITY RATIOS,
not completion odds ratios:

    g1 <= Gamma * g0,   g0 <= Gamma * g1,   Gamma >= 1.

Zero for both classes is permitted. Gamma=1 assumes equal mean completion
probabilities in the frozen stratum; it does not follow from randomized review
selection. Gamma=infinity removes this assumption. The assertion must hold for
the data-generating process and possible honest draws, not be chosen post hoc
because one realised sample looks convenient. A sufficient restricted model is
class-homogeneous completion within each stratum with the stated ratio bound.

Optional known/assumed bands [l_z(a), u_z(a)] further constrain g_z. With
heterogeneous item-wise bands, use an outer envelope guaranteed to contain any
possible selected-class average, not an unjustified average over returned cases.
The default uncalibrated bands are [0,1].

For tighter response-count inference assume that, conditional on the frozen
history, selected set and immutable losses, completion indicators across items
are independent at each deterministic age. They need not be independent across
ages or across cohorts. This assumption permits heterogeneous Bernoulli means.
Ordinary serial queues, shared outages and adaptive reviewer prioritization can
violate it. Merely including a load feature does not establish independence.
When that contract is unavailable, the system falls back to the arbitrary-delay
completion envelope and labels delay-based tightening unsupported.

For candidate count m_z (m for errors, n-m for correct items) and error allowance
delta, Hoeffding yields

    P(|K_z - m_z g_z| > sqrt(m_z log(2/delta)/2) | H_b,S,Z) <= delta.

For m_z>0 this produces the nuisance band

    C_z(m_z) = [ (K_z-r_z)/m_z, (K_z+r_z)/m_z ] intersect [0,1],
    r_z = sqrt(m_z log(2/delta)/2).

If m_z=0 require K_z=0 and use C_z=[0,1]. An impossible count is discarded.
For each m in [K1,n-K0], intersect C_0,C_1 with their supplied probability bands.
Retain m exactly when there exists a pair (g0,g1) in those bands satisfying the
Gamma inequalities. Rectangle feasibility reduces to nonempty bands and

    lower1 <= Gamma * upper0,
    lower0 <= Gamma * upper1.

Use outward rounding. If numerical reliability fails, widen the set or abstain.
Never turn an empty or uncomputed set into a zero-width confidence interval.
An empty feasible set is `assumption_conflict`, with no certified decision.
It does not prove that the model failed or identify which assumption failed.

For small, class-homogeneous delays, exact binomial-tail inversion could replace
the Hoeffding count bound later. It is deliberately not the initial default:
binomial intervals are not automatically exact for heterogeneous or correlated
completion indicators.

### From the selected sample to population error

The complete selected-sample loss m/n obeys the usual finite-population SRS
Hoeffding bound for the stratum population error p_h:

    |m/n - p_h| <= epsilon_h,
    epsilon_h = sqrt(log(2H/alpha_sel)/(2n_h)).

Use epsilon_h=0 for a census. For each retained m take

    [m/n-epsilon_h, m/n+epsilon_h] intersect [0,1].

Take its hull over retained m, then aggregate stratum endpoints with weights
N_h/N_b. This jointly accounts for the review design and possible outcome-dependent
completion. It is a confidence set for R_b under the stated response assumptions,
not a claim that a nuisance point estimate is correct.

With Gamma=infinity and [0,1] nuisance bands, all logically possible m remain.
The result reduces to the original conservative pending-completion envelope plus
sampling uncertainty. This is an important executable reduction test.

## Part 3 — a genuine continuous-monitoring contract

Use a conservative, auditable countable error-spending construction first.
Do not claim to have invented confidence sequences or use a fixed-alpha Wald
interval repeatedly.

For cohort b=1,2,..., reserve alpha_b = alpha * 6/(pi^2 b^2).
Split it into alpha_sel,b=alpha_b/2 and alpha_delay,b=alpha_b/2.
The single selected-sample concentration event for each cohort is charged once,
with a union over its H strata. That event covers its fixed latent m at ALL ages.

Register deterministic age looks a_k=k*Delta, k=1,2,..., at cohort admission.
For response type z in {0,1}, stratum h, look k, spend

    delta_bhzk = alpha_delay,b / (2H) * 6/(pi^2 k^2).

The sum over b,h,z,k plus all selection allowances is at most alpha.
At every fixed look, the true latent m survives the response test except on its
allocated event. A union bound therefore gives

    P(for every cohort b and every issued look k: R_b in C_bk) >= 1-alpha,

provided the selection and response assumptions hold. No independence across
looks or cohorts is used in this union bound. Inverting over nuisance candidates
requires no additional multiplicity penalty over m: only rejection of the true
m must be controlled.

At real times between looks, hold the last certificate for that SAME fixed
cohort target. Before its first look use [0,1]. Queue telemetry may update live,
but statistical estimates have a clearly displayed last-issued look time.
A label-triggered random look is not silently substituted for a deterministic
look. Optional stopping based on issued certificates is covered by their
simultaneous event. If an application requires arbitrary arrival-triggered
updates, it needs a separately justified process rather than reusing this proof.

Maintain the intersection of feasible m sets across past looks under the SAME
unchanged assumption/configuration version. For disjoint sealed cohorts, any
population-weighted combination of their simultaneous bounds covers the
corresponding union population, including a data-chosen union, on the same event.
This does not cover open cohorts, future predictions or overlapping membership.

If delay assumptions fail or are disabled, discard delay-dependent tightening,
retain the selection-only arbitrary-delay envelope, and record the reason.
A new configuration does not receive a fresh alpha budget unnoticed. Allocation
across protocol restarts and assumption versions is reserved in a persistent
family registry. Concretely, version/restart j receives alpha_j =
alpha_total * 6/(pi^2 j^2), and uses the above cohort/look construction within
alpha_j. Version numbers and the global family ceiling never reset after a
restart. Reusing a cohort under a changed configuration still consumes a reserved
version allowance. Revisions suspend affected certificates rather than silently
replacing their target. Underflow in a spending weight produces abstention or a
conservative endpoint, not a zero error allowance.

### Sensitivity frontier

For a configured Gamma range, compute the largest Gamma for which the decision
remains the same:

    Gamma_star = sup{Gamma >= 1: L(Gamma)>threshold}    for an alert,

or the analogous condition U(Gamma)<=threshold for a within-limit decision.
Feasible sets expand with Gamma, so bisection is permitted after testing
monotonicity. Report an unbounded frontier only when the arbitrary-delay envelope
supports the decision. A search cap yields `at_least_cap`, not infinity. If no
decision is available at Gamma=1, the frontier is absent.

Gamma_star measures robustness to an ASSUMED response imbalance. It is not an
estimate of the true Gamma and not a probability that the decision is correct.
The dashboard must display that distinction beside the interval.

## Part 4 — review allocation for threshold resolution

Before observing any current-cohort label, use prior forecast snapshots to score
feasible quota vectors by predicted unresolved decision time:

    J(n) = sum_{k=1..K_forecast} Delta *
           P_forecast(L_k(n,Gamma_design) <= threshold < U_k(n,Gamma_design)).

This is a restricted expected time without a resolved decision, through a fixed
forecast horizon. Select a feasible allocation that reduces J, subject to
sum n_h=B, n_h>=1, n_h<=N_h and queue/budget availability. Uniform sampling inside
each stratum preserves the recorded marginal pi_i. Freeze the allocation before
its draw. A model forecast can be wrong without invalidating the selection
probabilities or the certificate's separate assumptions.

Use exact enumeration when the number of strata/quotas permits it. Otherwise use
a declared greedy marginal-gain search with deterministic tie-breaking and a
fixed simulation seed. Record the objective, candidate allocations evaluated,
forecast version, search budget and chosen quotas. This aims at faster decisions;
it is not a proof of global fastest detection. Queue service priorities are
standard scheduling decisions and require no novelty claim.

If B is smaller than the proposed stratum count, merge strata by a deterministic
pre-label rule until H<=B, or use uniform sampling. If B=0, make no draw and report
no new information. Never delete a hard/slow/rare stratum to make results look
better. Each failed/expired request still consumes the configured acquisition
cost. Replacement queries require an explicit new design and budget event.
Selection, budget reservation and queue admission share one transaction.

## Four independent switches and safe reductions

1. `arrival_model_enabled`: on fits/snapshots a censored survival forecast; off
   uses a declared constant forecast for acquisition. It never changes what
   counts as legitimately available feedback.
2. `delay_correction_enabled`: on enables the feasible-count/sensitivity
   certificate under its declared response contract; off uses the baseline
   arbitrary-delay completion envelope. Review-selection correction always
   remains on whenever sampling is selective. Disabling selection correction
   would produce a knowingly biased monitor and is not an acceptable switch.
3. `anytime_enabled`: on uses the persistent cohort/look family spending plan;
   off permits a precommitted single-look certificate only. Additional looks
   may be descriptive but cannot issue another certified decision at the same
   alpha. Turning it off does not authorize repeated unadjusted inference.
4. `decision_allocation_enabled`: on uses the J objective; off uses uniform
   SRS. All probabilities, costs, seeds and reservations are logged in either case.

Every switch and assumption is part of a versioned protocol configuration. No
switch silently relaxes information order, positivity or reproducibility.
The existing estimator remains available as `baseline_completion_envelope`.

## File-level build plan, extending the current package

- `src/queuelens/config.py` — validated immutable protocol schema, four switches,
  assumptions, bins, threshold, budget, seeds, forecast/search limits and version.
- `src/queuelens/ledger.py` — append-only sequenced prediction, admission, draw,
  availability, revision, forecast, look, budget and decision events; canonical
  payload hashes and replay watermarks. Tamper detection is not administrator
  resistance. Save code/runtime manifests, not only a seed.
- `src/queuelens/eventlog.py` — preserve the two-clock migration and add links to
  operational ledger sequence numbers. Keep retrospective mode explicit.
- `src/queuelens/censoring.py` — at-risk exposure, censored duration records,
  discrete survival forecasting, conservative tails and versioned snapshots.
- `src/queuelens/delay_certificate.py` — count feasibility, nuisance-band checks,
  sampling radii, sensitivity frontiers, strict positivity checks and raw
  identified-mode weighting. Pure mathematical functions, independent of UI/DB.
- `src/queuelens/anytime.py` — persistent error family, deterministic look grid,
  issued-cutoff checks, safe reductions, configuration/revision invalidation and
  simultaneous cohort aggregation.
- `src/queuelens/allocation.py` — exact feasible quota enumeration or logged
  greedy approximation to J, deterministic stratum merging, all-candidate pi.
- `src/queuelens/queue.py`, `store.py`, `schedule.py`, `worker.py` — atomic
  budget/admission integration and restart-safe issuance; keep existing leases,
  labels, fixed audit designs and baseline routes where their contracts hold.
- `src/queuelens/api.py`, `web/index.html` — explicit protocol mode and switches;
  show pending count, estimand, raw point estimate when identified, interval,
  sensitivity assumption, Gamma frontier, issued time, decision reason and
  source watermark. Separate live telemetry from the certificate's cutoff.
- `src/queuelens/simulator.py` — causal event queue with isolated hidden truth,
  seeded losses/drift, outcome-dependent/service-correlated delays, error rarity,
  budgets and never-returned labels. No monitor-facing reference to the oracle.
- `tests/test_censoring.py`, `test_delay_certificate.py`, `test_anytime.py`,
  `test_allocation.py`, `test_ledger.py`, `test_simulator.py` — independent
  oracles, exact tiny-population enumeration, adversarial chronology, coverage
  and false-alarm checks. Existing regressions remain mandatory.
- `pyproject.toml` — pin any scientific calculation dependencies required for
  this mechanism separately from the optional River learner. Capture the actual
  resolved environment for replay.

## Phase 3 engineering acceptance, after approval and implementation

No cross-dataset benchmark or paper is planned. Repeated synthetic simulations
are statistical implementation checks, with known finite-cohort truths.

Enumerate tiny populations, draws, possible labels and delays independently of
the implementation. Verify complete-feedback reduction, Gamma=infinity
reduction, census exactness, sensitivity nesting and all four off-switch paths.
Check known G and deliberately misspecified G separately; only the former can
validate an identified-mode claim.

Attack heavy tails, outcome-dependent delays, no returns, shared outages,
correlated service, tiny budgets, zero budget, rare/absent errors, sudden drift,
reused seeds, overlapping populations, label revisions, duplicates, late imports,
restart/replay, empty windows, malformed timestamps and numerical underflow.
Shared-outage/serial-queue tests must demonstrate an explicit fallback or lack of
a tightened guarantee, not disguise dependence as independent Bernoulli noise.

Freeze the seeds and scenario configurations before running repeated checks.
Count whether ANY issued interval misses its true target over the entire run,
and whether ANY certified threshold decision is wrong. Report failures and
Monte Carlo uncertainty, including the possibility that a low rejection count
is just limited power. Do not tune the method to bring the observed percentage
below alpha. Simulation coverage supports implementation correctness; it does
not prove validity outside the model assumptions.

## Approval boundary

Approve this narrow, assumption-explicit mechanism and file plan before Phase 2.
In particular the proposed first implementation uses conservative count inversion
and countable error spending, not an unproved optimal allocator or a plug-in
survival confidence claim. Forecasts are advisory, non-identifiability is visible,
and real correlated queues can force the system back to conservative bounds.
