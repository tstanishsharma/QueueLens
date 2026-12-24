"""Chronological policy comparison through the persistent storage interface."""
import csv
from datetime import datetime,timezone,timedelta
from pathlib import Path
from random import Random
from statistics import mean
from tempfile import TemporaryDirectory
from queuelens import PredictionEvent,LabelEvent
from queuelens.store import AuditStore
from queuelens.risk import estimate_risk

def trial(path,seed,regime,policy):
    rng=Random(seed)
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    results=[]
    with AuditStore(path) as store:
        for block in range(10):
            timestamp=start+timedelta(seconds=block*100)
            truth={}
            for i in range(100):
                h=int(i>=50)
                p=(.5 if h==0 else .05) if regime=="reversal" and block>=5 else (.05 if h==0 else .5)
                label=h ^ int(rng.random()<p)
                event_id=f"{block}-{i}"
                truth[event_id]=label
                store.record_prediction(PredictionEvent('v',event_id,timestamp,.9 if h else .1,{}))
            args=('v',str(block),list(truth),timestamp,20)
            if policy.startswith("adaptive"):
                draw=store.create_adaptive_block(*args,seed=seed*100+block,horizon_seconds=10,
                         history_weight=.5 if policy=="adaptive_half" else 1.)
            else:
                draw=store.create_block(*args,policy=policy,seed=seed*100+block)
            for audit in draw:
                store.record_label(LabelEvent('v',audit.event_id,timestamp+timedelta(seconds=5),truth[audit.event_id]))
            rows,audits=store.replay_block('v',str(block),timestamp+timedelta(seconds=10))
            estimate=estimate_risk(rows,audits)
            oracle=mean((r['probability']>=.5)!=truth[r['event_id']] for r in rows)
            assert len(draw)==20 and estimate.pending==0
            results.append((estimate.lower-oracle)**2)
    return results

def main():
    policies=("uniform","balanced_prediction","adaptive","adaptive_half")
    records=[]
    with TemporaryDirectory() as directory:
        for regime in ("stable","reversal"):
            for policy in policies:
                values=[]
                for seed in range(10):
                    errors=trial(str(Path(directory)/f"{regime}-{policy}-{seed}.db"),seed,regime,policy)
                    for block,error in enumerate(errors):
                        records.append([regime,policy,seed,block,error])
                        if block>=5:values.append(error)
                print(regime,policy,"last-five-block MSE",round(mean(values),5),flush=True)
    with Path(__file__).with_name("saved_adaptive_results.csv").open("w",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["regime","policy","seed","block","squared_error"])
        writer.writerows(records)
if __name__=="__main__":
    main()
