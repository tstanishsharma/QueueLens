"""Development comparison on a fixed Elec2 slice with simulated feedback."""
import csv
from datetime import datetime,timezone,timedelta
from itertools import islice
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from river import datasets,linear_model,preprocessing
from queuelens import PredictionEvent,LabelEvent
from queuelens.store import AuditStore
from queuelens.risk import estimate_risk

def main():
    model=preprocessing.StandardScaler() | linear_model.LogisticRegression()
    stream=iter(datasets.Elec2())
    def features(x):return {k:v for k,v in x.items() if k!="date"}
    for x,y in islice(stream,2000):model.learn_one(features(x),y)
    for _ in islice(stream,10000):pass
    predictions=[(model.predict_proba_one(features(x)).get(True,.5),int(y))
                 for x,y in islice(stream,1000)]
    assert len(predictions)==1000
    records=[]
    with TemporaryDirectory() as folder:
        for policy in ("uniform","balanced_prediction","adaptive","adaptive_half"):
            for seed in range(3):
                with AuditStore(str(Path(folder)/f"{policy}-{seed}.db")) as store:
                    start=datetime(2026,1,1,tzinfo=timezone.utc)
                    for block in range(10):
                        timestamp=start+timedelta(seconds=block*100)
                        items=predictions[block*100:(block+1)*100]
                        truth={}
                        for i,(p,y) in enumerate(items):
                            event_id=f"{block}-{i}"
                            truth[event_id]=y
                            store.record_prediction(PredictionEvent('v',event_id,timestamp,p,{}))
                        args=('v',str(block),list(truth),timestamp,20)
                        if policy.startswith("adaptive"):
                            draw=store.create_adaptive_block(*args,seed=seed*100+block,horizon_seconds=10,
                                history_weight=.5 if policy=="adaptive_half" else 1.)
                        else:
                            draw=store.create_block(*args,policy=policy,seed=seed*100+block)
                        for a in draw:store.record_label(LabelEvent('v',a.event_id,timestamp+timedelta(seconds=5),truth[a.event_id]))
                        risk=estimate_risk(*store.replay_block('v',str(block),timestamp+timedelta(seconds=10)))
                        oracle=mean((p>=.5)!=y for p,y in items)
                        records.append([policy,seed,block,(risk.lower-oracle)**2])
            subset=[r[3] for r in records if r[0]==policy]
            print(policy,"MSE",round(mean(subset),6),flush=True)
    with Path(__file__).with_name("elec2_adaptive.csv").open("w",newline="") as f:
        writer=csv.writer(f);writer.writerow(["policy","audit_seed","block","squared_error"]);writer.writerows(records)
if __name__=="__main__":
    main()
