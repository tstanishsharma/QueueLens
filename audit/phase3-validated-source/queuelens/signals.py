"""ADWIN replay of returned reviews, ordered by label arrival."""
def change_signals(blocks, delta=.002):
    """Replay one fixed set of review batches. Requires optional River dependency."""
    from river.drift import ADWIN
    detector=ADWIN(delta=delta,clock=1)
    arrivals=[]
    seen=set()
    versions=set()
    for rows,audits in blocks:
        by_id={row["event_id"]:row for row in rows}
        for audit in audits:
            row=by_id[audit.event_id]
            versions.add(row["model_version"])
            key=(row["model_version"],row["event_id"])
            if key in seen:
                raise ValueError("Review batches overlap")
            seen.add(key)
            if row["label"] is not None:
                arrivals.append((row["arrival_time"],row["event_id"],row))
    if len(versions)>1:
        raise ValueError("Review batches must use one model version")
    signals=[]
    for index,(_,event_id,row) in enumerate(sorted(arrivals),1):
        detector.update(int((row["probability"]>=.5)!=row["label"]))
        if detector.drift_detected:
            signals.append(dict(arrival_time=row["arrival_time"],event_id=event_id,
                                reviews_seen=index,window_mean_error=float(detector.estimation)))
    return dict(reviews_seen=len(arrivals),signals=signals,delta=delta,
                scope="Changes in returned-review error; review selection and delays can affect this signal.")
