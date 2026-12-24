"""Threshold decisions for a prespecified block of binary predictions."""
from dataclasses import dataclass
from math import log, sqrt
from collections import Counter
from .risk import estimate_risk

@dataclass(frozen=True)
class Decision:
    status: str
    lower: float
    upper: float

def decide(rows, requests, *, threshold, alpha=0.05):
    """Stratum-wise Hoeffding bounds with a union bound across sampled strata.

    Assumes simple random sampling without replacement within each stratum.
    The complete sampled mean lies inside the pending-label bounds at every
    replay time. Coverage is for one prespecified block and draw.
    """
    if not 0 <= threshold <= 1 or not 0 < alpha < 1:
        raise ValueError("threshold must be in [0,1] and alpha in (0,1)")
    rows, requests = list(rows), list(requests)
    risk = estimate_risk(rows, requests)
    counts = Counter(a.stratum for a in requests)
    probabilities = {a.stratum: a.inclusion_probability for a in requests}
    sampled = [h for h in counts if probabilities[h] < 1]
    margin = 0.0
    for h in sampled:
        population_share = counts[h] / (probabilities[h] * len(rows))
        radius = sqrt(log(2 * len(sampled) / alpha) / (2 * counts[h]))
        margin += population_share * min(1, radius)
    lower = max(0., risk.lower - margin)
    upper = min(1., risk.upper + margin)
    status = "insufficient_evidence"
    if lower > threshold:
        status = "alert"
    elif upper <= threshold:
        status = "within_limit"
    return Decision(status, lower, upper)
