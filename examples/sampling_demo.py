"""Compare a uniform audit with a prediction-class-balanced audit."""

from queuelens import Candidate, allocate_audits

candidates = [Candidate(f"event-{i:02d}", int(i < 8)) for i in range(12)]
for policy in ("uniform", "balanced_prediction"):
    selected = allocate_audits(
        candidates, 4, block_id="block-001", policy=policy, seed=17
    )
    print(f"\n{policy}: {len(selected)} requests")
    for item in selected:
        print(
            f"  {item.event_id}: {item.stratum}, "
            f"inclusion_probability={item.inclusion_probability:.3f}"
        )
