"""Fixed-window risk decisions across independent uniform audit draws."""
from math import isclose, log, sqrt
from .risk import estimate_risk
from .decision import Decision, decide

def decide_window(blocks, *, threshold=.3, alpha=.05, bound="hoeffding", assume_fixed_independent=False):
    """Population-weighted bounds for disjoint uniform-sampled blocks.

    Default: simultaneous per-block bounds combined by a union bound. Each block
    must be fixed before its own honest draw. Later populations may depend on
    previous reviews. The optional pooled baseline additionally assumes all
    populations are fixed independently of every draw and draws are independent.
    Neither option covers arbitrary repeated selection of new windows.
    """
    if type(assume_fixed_independent) is not bool:
        raise ValueError("The fixed-independent contract must be explicit boolean")
    if bound not in ("hoeffding", "kl"):
        raise ValueError("Unknown bound")
    if not 0 <= threshold <= 1 or not 0 < alpha < 1:
        raise ValueError("Invalid threshold or alpha")
    blocks = [(list(rows), list(audits)) for rows, audits in blocks]
    if not blocks:
        raise ValueError("At least one block required")
    total = sum(len(rows) for rows, _ in blocks)
    lower = upper = concentration = 0.
    identities = set()
    population_ids = set()
    random_seeds = set()
    versions = set()
    for rows, audits in blocks:
        risk = estimate_risk(rows, audits)
        keys={(r["model_version"],r["event_id"]) for r in rows}
        if population_ids.intersection(keys):
            raise ValueError("Window blocks must have disjoint population membership")
        population_ids.update(keys)
        if audits[0].policy != "uniform":
            raise ValueError("Rolling estimator currently requires uniform samples")
        if len(audits)<len(rows):
            if audits[0].seed in random_seeds:
                raise ValueError("Rolling samples require independent random streams; repeated seeds are unsupported")
            random_seeds.add(audits[0].seed)
        identity = audits[0].block_id
        if identity in identities:
            raise ValueError("Block IDs must be distinct")
        identities.add(identity)
        versions.update(row["model_version"] for row in rows)
        share = len(rows) / total
        lower += share * risk.lower
        upper += share * risk.upper
        if len(audits) < len(rows):
            concentration += share**2 / len(audits)
    if len(versions) != 1:
        raise ValueError("All blocks must use the same model version")
    if bound=="kl":
        fractions=[len(draw)/len(rows) for rows,draw in blocks]
        if not all(isclose(f,fractions[0]) for f in fractions):
            raise ValueError("KL bound requires equal sampling fractions across blocks")
    if not assume_fixed_independent:
        endpoints=[]
        for rows,audits in blocks:
            risk=estimate_risk(rows,audits)
            if bound=="hoeffding":
                interval=decide(rows,audits,threshold=threshold,alpha=alpha/len(blocks))
                endpoints.append((interval.lower,interval.upper))
            elif len(audits)==len(rows):
                endpoints.append((risk.lower,risk.upper))
            else:
                target=log(2*len(blocks)/alpha)/len(audits)
                endpoints.append((_endpoint(risk.lower,target,False),_endpoint(risk.upper,target,True)))
        lower=sum(len(rows)/total*interval[0] for (rows,_),interval in zip(blocks,endpoints))
        upper=sum(len(rows)/total*interval[1] for (rows,_),interval in zip(blocks,endpoints))
        status="alert" if lower>threshold else "within_limit" if upper<=threshold else "insufficient_evidence"
        return Decision(status,lower,upper)
    margin = sqrt(concentration * log(2/alpha) / 2)
    lower, upper = max(0., lower-margin), min(1., upper+margin)
    if bound == "kl" and concentration > 0:
        fractions = [len(audits)/len(rows) for rows, audits in blocks]
        if not all(isclose(f, fractions[0]) for f in fractions):
            raise ValueError("KL bound requires equal sampling fractions across blocks")
        raw_lower = sum(len(rows)/total * estimate_risk(rows, audits).lower for rows, audits in blocks)
        raw_upper = sum(len(rows)/total * estimate_risk(rows, audits).upper for rows, audits in blocks)
        sample_size = sum(len(audits) for _, audits in blocks)
        lower = _endpoint(raw_lower, log(2/alpha)/sample_size, False)
        upper = _endpoint(raw_upper, log(2/alpha)/sample_size, True)
    status = "insufficient_evidence"
    if lower > threshold:
        status = "alert"
    elif upper <= threshold:
        status = "within_limit"
    return Decision(status, lower, upper)


def _endpoint(observed, target, upper):
    """Invert binary KL divergence using bisection."""
    if observed == 0 and not upper:
        return 0.
    if observed == 1 and upper:
        return 1.
    observed = min(1., max(0., observed))
    if observed == 1 and upper:
        return 1.
    if observed == 0 and not upper:
        return 0.
    left, right = (observed, 1.) if upper else (0., observed)
    for _ in range(60):
        candidate = (left + right)/2
        if candidate <= 0 or candidate >= 1:
            return candidate
        divergence = 0.
        if observed > 0:
            divergence += observed * log(observed/candidate)
        if observed < 1:
            divergence += (1-observed) * log((1-observed)/(1-candidate))
        if (divergence > target) == upper:
            right = candidate
        else:
            left = candidate
    return (left+right)/2
