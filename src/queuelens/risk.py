"""Design-based binary error estimates for one complete allocator block."""
from dataclasses import dataclass
from collections import Counter, defaultdict
from math import isclose, sqrt, isfinite
from statistics import variance

@dataclass(frozen=True)
class Risk:
    lower: float
    upper: float
    pending: int
    standard_error: float | None

def estimate_risk(rows, requests):
    """Use one model's as-of replay rows and its complete uniform or stratified draw.

    Bounds cover possible completed sample estimates. Standard error uses
    stratified sampling without replacement after the last label arrives.
    """
    rows = list(rows)
    requests = list(requests)
    if not rows or not requests:
        raise ValueError("A populated block with positive review budget is required")
    for row in rows:
        if not isfinite(row["probability"]) or not 0 <= row["probability"] <= 1:
            raise ValueError("Prediction probability must be finite and in [0,1]")
        if row["label"] is not None and (type(row["label"]) is not int or row["label"] not in (0,1)):
            raise ValueError("Observed label must be integer zero or one")
    by_id = {r["event_id"]: r for r in rows}
    if len(by_id) != len(rows) or len({r["model_version"] for r in rows}) != 1:
        raise ValueError("Supply unique predictions for one model version")
    designs = {(a.policy, a.block_id, a.seed) for a in requests}
    if len(designs) != 1 or len({a.event_id for a in requests}) != len(requests):
        raise ValueError("Supply one audit draw with unique IDs")
    policy = requests[0].policy
    if policy not in ("uniform", "balanced_prediction", "adaptive"):
        raise ValueError("Unknown sampling design")
    def group(row):
        return "all" if policy == "uniform" else f"predicted_class={int(row['probability'] >= .5)}"
    sizes = Counter(group(row) for row in rows)
    counts = Counter(a.stratum for a in requests)
    if sizes.keys() != counts.keys():
        raise ValueError("A stratum lacks review coverage or does not belong to this block")
    losses = defaultdict(list)
    lower = missing = 0.
    pending = 0
    for audit in requests:
        row = by_id.get(audit.event_id)
        h = audit.stratum
        if row is None or group(row) != h or not isclose(audit.inclusion_probability, counts[h]/sizes[h]):
            raise ValueError("Audit record does not match the block design")
        if row.get("revision") not in (None,1):
            raise ValueError("Revised labels change the fixed-loss target; baseline inference is suspended")
        weight = sizes[h] / (len(rows) * counts[h])
        if row["label"] is None:
            pending += 1
            missing += weight
        else:
            loss = int((row["probability"] >= .5) != row["label"])
            losses[h].append(loss)
            lower += weight * loss
    se = None
    if pending == 0 and all(counts[h] >= 2 or counts[h] == sizes[h] for h in sizes):
        se = sqrt(sum((sizes[h]/len(rows))**2 * (1-counts[h]/sizes[h]) *
                      variance(losses[h])/counts[h] for h in sizes if counts[h] < sizes[h]))
    return Risk(max(0.,min(1.,lower)), max(0.,min(1.,lower + missing)), pending, se)
