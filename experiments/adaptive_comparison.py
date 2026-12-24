"""Paired synthetic review-policy comparison, with independent historical labels."""
from random import Random
from statistics import mean
from pathlib import Path
import csv
from queuelens import Candidate, allocate_audits
from queuelens.adaptive import GroupHistory, allocate_adaptive
from queuelens.risk import estimate_risk

def main(seed_start=0, include_shrunk=False, output_name="adaptive_comparison.csv"):
    destination=Path(__file__).with_name(output_name)
    all_results=[]
    for regime in ("stable","history_reversal","slow_high_error"):
        for seed in range(seed_start,seed_start+200):
            rng=Random(seed)
            history={}
            for h,p in [(0,.05),(1,.5)]:
                errors=sum(rng.random()<p for _ in range(100))
                history[h]=GroupHistory((errors+1)/102,.9 if h==0 else .2 if regime=="slow_high_error" else .9)
            rows=[]
            arrived={}
            for i in range(200):
                h=int(i>=100)
                p=(.5 if h==0 else .05) if regime=="history_reversal" else (.05 if h==0 else .5)
                wrong=rng.random()<p
                rows.append(dict(event_id=str(i),model_version='v',probability=.9 if h else .1,
                                 label=h ^ int(wrong)))
                arrived[str(i)]=rng.random()<(.2 if regime=="slow_high_error" and h else .9)
            truth=mean((r["probability"]>=.5)!=r["label"] for r in rows)
            candidates=[Candidate(r["event_id"],int(r["probability"]>=.5)) for r in rows]
            for policy in (("uniform","balanced_prediction","adaptive","adaptive_shrunk") if include_shrunk else ("uniform","balanced_prediction","adaptive")):
                if policy.startswith("adaptive"):
                    draw=allocate_adaptive(candidates,20,block_id="b",history=history,seed=seed,history_weight=.5 if policy=="adaptive_shrunk" else 1.)
                else:
                    draw=allocate_audits(candidates,20,block_id="b",policy=policy,seed=seed)
                full=estimate_risk(rows,draw)
                partial=estimate_risk([dict(r,label=r["label"] if arrived[r["event_id"]] else None)
                                       for r in rows],draw)
                assert len(draw)==20
                assert partial.lower <= full.lower+1e-12 and partial.upper >= full.upper-1e-12
                all_results.append([regime,seed,policy,full.lower-truth,
                                    (full.lower-truth)**2,partial.upper-partial.lower])
    with destination.open("w",newline="") as f:
        writer=csv.writer(f);writer.writerow(["regime","seed","policy","bias","squared_error","pending_width"])
        writer.writerows(all_results)
    for regime in ("stable","history_reversal","slow_high_error"):
        for policy in (("uniform","balanced_prediction","adaptive","adaptive_shrunk") if include_shrunk else ("uniform","balanced_prediction","adaptive")):
            subset=[r for r in all_results if r[0]==regime and r[2]==policy]
            print(regime,policy,"MSE",round(mean(r[4] for r in subset),5),
                  "pending width",round(mean(r[5] for r in subset),3))
if __name__=="__main__":
    main()
