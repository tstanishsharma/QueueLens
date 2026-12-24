"""Reproducible, budget-limited audit sampling.

Selection uses only prediction metadata. Labels are intentionally absent from
this module's interface so a sampling policy cannot inspect outcomes.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import random
from typing import Iterable, Literal


Policy = Literal["uniform", "balanced_prediction"]


@dataclass(frozen=True)
class Candidate:
    event_id: str
    predicted_class: int


@dataclass(frozen=True)
class AuditSelection:
    event_id: str
    stratum: str
    inclusion_probability: float
    block_id: str
    policy: str
    seed: int


def _allocate(capacities: dict[str, int], budget: int, balanced: bool) -> dict[str, int]:
    """Allocate an exact SRS quota per stratum, respecting capacities."""
    keys = list(capacities)
    allocation = {key: 0 for key in keys}
    if budget < 0 or budget > sum(capacities.values()):
        raise ValueError("budget must be between zero and the candidate count")
    if not budget:
        return allocation

    if balanced and budget >= len(keys):
        for key in keys:
            allocation[key] = 1
        remaining = budget - len(keys)
    else:
        remaining = budget

    # Allocate remaining slots to the least-sampled available stratum. Ties
    # are broken by stable stratum key. Every candidate in a stratum then has
    # the same known inclusion probability n_h/N_h.
    while remaining:
        eligible = [key for key in keys if allocation[key] < capacities[key]]
        if not eligible:
            raise ValueError("could not allocate requested budget")
        key = min(eligible, key=lambda item: (allocation[item] / capacities[item], item))
        allocation[key] += 1
        remaining -= 1
    return allocation


def allocate_audits(
    candidates: Iterable[Candidate],
    budget: int,
    *,
    block_id: str,
    policy: Policy = "uniform",
    seed: int = 0,
) -> list[AuditSelection]:
    """Select a fixed-size sample and return each candidate's inclusion chance.

    `uniform` samples uniformly from the full block. `balanced_prediction`
    ensures at least one sample from each nonempty predicted-class stratum
    when the budget permits, then allocates remaining slots to the currently
    least-sampled stratum. Both use simple random sampling without replacement
    inside each stratum. Probabilities are design probabilities, not estimates.
    """
    if policy not in ("uniform", "balanced_prediction"):
        raise ValueError(f"unknown audit policy: {policy}")
    if not block_id:
        raise ValueError("block_id must be non-empty")
    items = list(candidates)
    if len({item.event_id for item in items}) != len(items):
        raise ValueError("candidate event IDs must be unique within a block")
    if any(not item.event_id or (type(item.predicted_class) is not int or item.predicted_class not in (0, 1)) for item in items):
        raise ValueError("candidates need non-empty IDs and predicted class 0 or 1")
    if type(budget) is not int or type(seed) is not int:
        raise ValueError("budget and seed must be integers")
    if budget < 0 or budget > len(items):
        raise ValueError("budget must be between zero and candidate count")
    if not items or budget == 0:
        return []

    strata: dict[str, list[Candidate]] = {}
    for item in items:
        key = f"predicted_class={item.predicted_class}" if policy == "balanced_prediction" else "all"
        strata.setdefault(key, []).append(item)
    if budget < len(strata):
        raise ValueError("Budget cannot provide positive probability to every stratum; use uniform sampling")
    quotas = _allocate(
        {key: len(group) for key, group in strata.items()}, budget,
        balanced=(policy == "balanced_prediction"),
    )

    rng = random.Random(seed)
    selected: list[AuditSelection] = []
    for key in sorted(strata):
        group = strata[key]
        quota = quotas[key]
        if quota == 0:
            continue
        probability = quota / len(group)
        for item in rng.sample(group, quota):
            selected.append(AuditSelection(
                event_id=item.event_id,
                stratum=key,
                inclusion_probability=probability,
                block_id=block_id,
                policy=policy,
                seed=seed,
            ))
    if len(selected) != budget:
        raise AssertionError("allocator did not meet the exact review budget")
    return sorted(selected, key=lambda item: item.event_id)
