> Audit update: this document describes the original baseline. The authoritative
> corrections, two-clock replay contract, conservative rolling default and
> remaining assumptions are in `audit/PHASE_0_AUDIT.md`. Phase 2 is unbuilt.

# Research continuation and contribution boundaries

## Implemented work

QueueLens combines logged random review designs, inverse-probability error
estimation, pending-label bounds, threshold decisions, finite monitoring
schedules and reproducible replay. The adaptive policy uses previous review
summaries and a configurable history weight. The software records the quota
design and history snapshot used for each adaptive batch.

## Evidence so far

Synthetic development comparisons show that history-based allocation can reduce
estimation MSE under stable group behavior. Reversed history can remove the
benefit or increase error. A small Elec2 comparison showed a modest MSE reduction,
using one slice and three audit seeds. That sample cannot support a broad claim.

A matched ADWIN experiment detected all tested changes while the QueueLens
threshold monitor missed some. An additional experiment demonstrated their
distinct objectives for stable high error and improving models. These findings
must remain visible in a paper.

The exact estimator check covers all 64 populations, 576 samples and 9,216
missing-label patterns for a six-element stratified design. General proofs and
independent statistical review are still required. A fixed finite alpha
allocation addresses the selected schedule under its sampling assumptions.

## Next confirmatory protocol

Choose the primary objective before further tuning. For estimation, compare
full-feedback MSE, deadline pending width and group error. For monitoring,
compare incorrect threshold decisions, missed threshold violations, abstention
and detection time. Keep ADWIN change signals as their own outcome.

Freeze one adaptive configuration and compare uniform, stratified, variance-only,
return-aware and history-weight variants. Vary history reversal, outcome-dependent
delays, group imbalance and permanently missing reviews. Use untouched synthetic
seeds and multiple chronological real-data slices. Original timestamps for
review confirmation are needed to validate real delay behavior.

Treat entire independent streams as the unit for synthetic uncertainty estimates.
For a fixed real stream with repeated audit seeds, report uncertainty conditional
on that stream. Use temporal blocks for dependence-sensitive analysis. Predeclare
primary contrasts, effect sizes, paired intervals and multiplicity handling.
Retain unsuccessful runs and negative results.

## Manuscript readiness

Existing abstracts and outlines in Presentation.md are proposals. Experimental
sections must be rewritten from archived runs with explicit configuration and
dataset hashes. A faculty reviewer should reproduce a figure and inspect the
mathematical argument before submission. Current novelty is unverified and
publication suitability depends on the final evidence.

## University invention review

The release implements active-job capacity limits, deadline ordering, expiring leases, retry limits and metadata-only batch retrieval. These controls use established techniques. Their research novelty and a patent-oriented mechanism remain unverified. A patent application needs a concrete mechanism, a technical effect,
inventor contributions and a claim-level prior-art search. The earlier review
did not verify patent families. Existing open-source methods retain their
original ownership and licence obligations.

Prepare a confidential university disclosure only after identifying a specific
mechanism. Include architecture, enabling details, alternative implementations,
measured resource effects, closest publications and patents, contributor records,
VIT resource and ownership terms, and any prior public disclosures. Seek VIT IP
office guidance before public release of enabling invention details. Eligibility
and grant remain decisions for the relevant authorities.


## Additional engineering and learning evidence

The review-learning experiment now supports uniform, stratified and adaptive
selection. It trains only from selected labels after their scheduled arrival.
The tested abrupt label reversal remained poorly handled. Successful label
consumption establishes the learning-loop implementation, while effective
adaptation requires stronger methods and independent comparisons.

The incident summary reports risk and feedback evidence while retaining an
unidentified causal conclusion. Additional assumptions or external evidence are
required to distinguish causes that produce the same observed feedback.

A metadata retrieval microbenchmark reduced Python allocations for one selected
batch versus full population retrieval with features. It measures different
required data scopes and does not establish a new algorithm or a global RSS cap.
