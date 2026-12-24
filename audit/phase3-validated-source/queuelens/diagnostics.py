"""Describe risk and feedback evidence without inferring an incident's cause."""
from datetime import datetime
from .decision import decide
from .rolling import decide_window

def diagnose(blocks,threshold=.3,alpha=.05):
    if not blocks:
        raise ValueError("At least one batch required")
    versions={row["model_version"] for rows,_ in blocks for row in rows}
    if len(versions)!=1:
        raise ValueError("Choose one model version")
    identity=set()
    population=set()
    pending=returned=errors=0
    latencies=[]
    for rows,audits in blocks:
        keys={(row["model_version"],row["event_id"]) for row in rows}
        if population.intersection(keys):
            raise ValueError("Review block populations overlap")
        population.update(keys)
        by_id={row["event_id"]:row for row in rows}
        for audit in audits:
            if audit.event_id in identity:
                raise ValueError("Review batches overlap")
            identity.add(audit.event_id)
            row=by_id[audit.event_id]
            if row["label"] is None:
                pending+=1
            else:
                returned+=1
                errors+=int((row["probability"]>=.5)!=row["label"])
                latencies.append((datetime.fromisoformat(row["arrival_time"])-
                                  datetime.fromisoformat(row["event_time"])).total_seconds())
    decision=decide(*blocks[0],threshold=threshold,alpha=alpha) if len(blocks)==1 else decide_window(
        blocks,threshold=threshold,alpha=alpha)
    if decision.status=="alert":
        assessment="high_error_with_pending_reviews" if pending else "high_error_evidence"
    elif decision.status=="within_limit":
        assessment="error_within_limit"
    elif pending:
        assessment="monitoring_limited_by_pending_feedback"
    else:
        assessment="sampling_uncertainty"
    return dict(assessment=assessment,risk_decision=decision.status,
                risk_lower=decision.lower,risk_upper=decision.upper,
                requested=returned+pending,returned=returned,pending=pending,
                returned_review_error=errors/returned if returned else None,
                mean_feedback_seconds=sum(latencies)/len(latencies) if latencies else None,
                causal_conclusion="Cause remains unidentified from these observations alone.")
