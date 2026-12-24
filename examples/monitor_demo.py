"""Replay a fixed review budget as delayed labels arrive."""
from datetime import datetime, timezone, timedelta
from queuelens import EventLog, PredictionEvent, LabelEvent, Candidate, allocate_audits

from queuelens.decision import decide
from queuelens.risk import estimate_risk

def main():
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    with EventLog(":memory:") as log:
        for i in range(12):
            log.record_prediction(PredictionEvent("demo", str(i), start, (i+1)/14, {}))
        rows = log.replay("demo", start)
        candidates = [Candidate(r["event_id"], int(r["probability"] >= .5)) for r in rows]
        requests = allocate_audits(candidates, 4, block_id="first", seed=17)
        for i, request in enumerate(requests, 1):
            log.record_label(LabelEvent("demo", request.event_id, start + timedelta(hours=i), i%2))
        for hour in range(5):
            rows = log.replay("demo", start + timedelta(hours=hour))
            risk = estimate_risk(rows, requests)
            decision = decide(rows, requests, threshold=0.30)
            print(f"Decision at 30%: {decision.status}")
            print(f"Hour {hour}: {risk.pending} pending, estimate bounds "
                  f"{risk.lower:.0%} to {risk.upper:.0%}, standard error {risk.standard_error}")

if __name__ == "__main__":
    main()
