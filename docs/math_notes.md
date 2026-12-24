> Audit update: this document describes the original baseline. The authoritative
> corrections, two-clock replay contract, conservative rolling default and
> remaining assumptions are in `audit/PHASE_0_AUDIT.md`. Phase 2 is unbuilt.

# Statistical notes for faculty review

These notes describe established sampling and concentration arguments underlying
the implementation. They provide assumptions for independent review.

## Population and sampling design

Fix one block of N predictions and their eventual binary losses. Within stratum h,
N_h items exist and n_h are sampled uniformly without replacement. Quotas may be
chosen from previous information, before observing this block's selected labels.
Every nonempty population stratum requires positive inclusion probability.

Conditional on the fixed population and quotas, each item's inclusion probability
is pi_h = n_h/N_h. Linearity of expectation gives

E[sum_selected(loss_i/pi_i)/N] = sum_population(loss_i)/N.

Thus the weighted complete-sample estimator is design-unbiased. This conclusion
requires labels for every selected item or a separate justified missingness method.
A returned-only mean generally targets a different population.

## Variance

For independent draws across strata, the sampling variance is

sum_h (N_h/N)^2 (1 - n_h/N_h) S_h^2/n_h,

where S_h^2 is finite-population variance with denominator N_h - 1. Replacing it
with the usual sample variance gives an unbiased variance estimate when n_h >= 2.
A fully sampled stratum contributes zero variance. A non-census singleton sample
cannot estimate its own variance.

## Pending labels

Assign loss zero to each pending selected label for the lower eventual-estimate
bound and loss one for the upper bound. Positive inclusion weights make the
eventual complete-sample estimate lie between these bounds. They address missing
selected labels. Sampling uncertainty must be added to bound population error.

## Single-batch confidence decisions

For binary sampling without replacement, the usual Hoeffding sampling bound is
conservative. In stratum h, a two-sided radius is
sqrt(log(2K/alpha)/(2 n_h)) for K non-census strata. Census strata have radius zero.
A union bound and population-share weighted sum yield the implemented total
radius. The pending lower and upper estimates expand it until labels arrive.
Threshold decisions use those expanded bounds.

## Uniform rolling windows

Fix disjoint block populations and independent uniform draws. Block b has share
w_b = N_b/N and sample size n_b. Hoeffding moment-generating-function bounds
combine to a radius sqrt(V log(2/alpha)/2), with

V = sum_non_census_blocks w_b^2/n_b.

The code requires distinct sampling seeds for non-census blocks to reject the
obvious reuse of an identical pseudorandom stream. Distinct seeds alone do not
prove statistical independence. Independent randomization remains an assumption.

If all blocks have equal sampling fraction, pooled sample weights equal population
weights. Sampling-without-replacement exponential moments are bounded by
with-replacement moments. Independence across blocks and concavity of
log(1 - p + p exp(lambda)) in p give a Bernoulli moment bound at the pooled
population mean. Chernoff inversion gives the binary KL confidence endpoints
implemented in rolling.py. The code keeps the Hoeffding alternative.

These rolling arguments assume the fixed populations and sampling independence.
When earlier sampled labels update the predictor and change later populations,
a conditional sequential or martingale analysis is required. The current online
learning experiment therefore uses per-block assessments.

## Scheduled checks

For a fixed finite plan of M checks, allocating alpha/M to each supports a union
bound over the prespecified family under the corresponding sampling assumptions.
Window overlap does not itself invalidate the union bound. Data-dependent
selection of additional windows requires a new justification.

## Failure diagnosis

Two distinct underlying processes may induce the same observed, selectively
returned feedback. The software reports evidence and an unidentified causal
conclusion in that case. Queue telemetry and labels provide additional
observations, while causal identification requires assumptions or external data.

The exact enumeration script validates a six-item case. Broader empirical
coverage checks, formal review and comparisons with existing statistical
monitoring methods remain necessary.
