"""Experimental history-informed review quotas for binary prediction groups."""
from dataclasses import dataclass
from math import isfinite
from random import Random
from .sampling import AuditSelection

@dataclass(frozen=True)
class GroupHistory:
    """Summaries of prior reviews, supplied before sampling the current block."""
    error_probability: float = .5
    return_probability: float = .5

def allocate_adaptive(candidates, budget, *, block_id, history=None, seed=0, minimum=2, history_weight=1.0):
    """Reserve group coverage then greedily allocate variance-reduction scores.

    Scores use N_h² p_h(1-p_h) q_h / [n_h(n_h+1)].
    Group histories must use only information available before this block's
    selection. This function cannot establish the provenance of supplied history.
    """
    if not isfinite(history_weight) or not 0 <= history_weight <= 1:
        raise ValueError("history_weight must be finite and in [0,1]")
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    candidates = list(candidates)
    history = history or {}
    if type(budget) is not int or type(minimum) is not int or minimum < 1:
        raise ValueError("Budget and minimum must be integers, minimum positive")
    if not block_id or not candidates or not 0 < budget <= len(candidates):
        raise ValueError("Require a block, candidates and feasible positive budget")
    if len({c.event_id for c in candidates}) != len(candidates):
        raise ValueError("Candidate IDs must be unique")
    groups = {}
    for candidate in candidates:
        if not candidate.event_id or (type(candidate.predicted_class) is not int or candidate.predicted_class not in (0,1)):
            raise ValueError("Invalid candidate")
        groups.setdefault(candidate.predicted_class,[]).append(candidate)
    settings = {}
    for key in groups:
        setting = history.get(key,GroupHistory())
        if any(not isfinite(value) or not 0 <= value <= 1
               for value in (setting.error_probability,setting.return_probability)):
            raise ValueError("History probabilities must be finite and in [0,1]")
        settings[key] = setting
    quotas = {key:min(minimum,len(group)) for key,group in groups.items()}
    if sum(quotas.values()) > budget:
        raise ValueError("Budget cannot meet minimum group coverage")
    while sum(quotas.values()) < budget:
        eligible = [key for key in groups if quotas[key] < len(groups[key])]
        def priority(key):
            n = quotas[key]
            p = history_weight * settings[key].error_probability + (1-history_weight)*.5
            q = settings[key].return_probability
            score = len(groups[key])**2 * p*(1-p)*q/(n*(n+1))
            return score, -key
        quotas[max(eligible,key=priority)] += 1
    rng = Random(seed)
    selected = []
    for key in sorted(groups):
        for candidate in rng.sample(groups[key],quotas[key]):
            selected.append(AuditSelection(candidate.event_id,f"predicted_class={key}",
                quotas[key]/len(groups[key]),block_id,"adaptive",seed))
    return sorted(selected,key=lambda item:item.event_id)
