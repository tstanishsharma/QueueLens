"""Persist frozen River predictions and simulate delayed audit feedback."""
import argparse
import json
from datetime import datetime, timedelta, timezone
from itertools import islice
from pathlib import Path
from river import datasets, linear_model, preprocessing
from queuelens import PredictionEvent, LabelEvent
from queuelens.store import AuditStore
from queuelens.rolling import decide_window

def run(database, reverse=False, source="sea", drop_date=False, skip_after_warmup=0, review_budget=20):
    if type(skip_after_warmup) is not int or skip_after_warmup < 0:
        raise ValueError("skip_after_warmup must be a nonnegative integer")
    if type(review_budget) is not int or not 1 <= review_budget <= 200:
        raise ValueError("review_budget must be an integer between 1 and 200")
    model = preprocessing.StandardScaler() | linear_model.LogisticRegression()
    if source not in ("sea","elec2"):
        raise ValueError("Unknown dataset")
    data = datasets.synth.SEA(seed=77) if source == "sea" else datasets.Elec2()
    def features():
        for x,y in data:
            yield ({k:v for k,v in x.items() if k != "date"} if drop_date else x),y
    stream = iter(features())
    warmup_positive = 0
    for x,y in islice(stream,2000):
        warmup_positive += int(y)
        model.learn_one(x,y)
    majority = int(warmup_positive >= 1000)
    for _ in islice(stream,skip_after_warmup):
        pass
    version = f"river-{source}-"+("reversed" if reverse else "stable")+("-no-date" if drop_date else "")
    if skip_after_warmup:
        version += f"-skip{skip_after_warmup}"
    if review_budget != 20:
        version += f"-budget{review_budget}"
    start = datetime(2026,1,1,tzinfo=timezone.utc)
    summary = []
    with AuditStore(database) as store:
        for block in range(10):
            truth, ids = {}, []
            for index,(x,y) in enumerate(islice(stream,200)):
                event_id = f"{block}-{index}"
                timestamp = start + timedelta(seconds=block*200+index)
                p = model.predict_proba_one(x).get(True,.5)
                store.record_prediction(PredictionEvent(version,event_id,timestamp,p,x))
                truth[event_id] = int(y) ^ int(reverse and block>=5)
                ids.append(event_id)
            request_time = start+timedelta(seconds=block*200+199)
            selected = store.create_block(version,str(block),ids,request_time,review_budget,seed=100+block)
            for audit in selected:
                store.record_label(LabelEvent(version,audit.event_id,
                    request_time+timedelta(seconds=100),truth[audit.event_id]))
            # The monitor sees only due labels. Oracle values stay in this evaluator.
            cutoff = request_time+timedelta(seconds=100)
            window = [store.replay_block(version,str(b),cutoff)
                      for b in range(max(0,block-4),block+1)]
            decision = decide_window(window,threshold=.3,alpha=.05/10,bound="kl")
            prediction_rows,_ = store.replay_block(version,str(block),cutoff)
            full_error = sum((r["probability"]>=.5)!=truth[r["event_id"]]
                             for r in prediction_rows)/200
            summary.append(dict(block=block,oracle_error=full_error,
                                majority_baseline_error=sum(majority != y for y in truth.values())/200,
                                predicted_positive_fraction=sum(r["probability"]>=.5 for r in prediction_rows)/200,
                                true_positive_fraction=sum(truth.values())/200,
                                min_probability=min(r["probability"] for r in prediction_rows),
                                max_probability=max(r["probability"] for r in prediction_rows),
                                lower=decision.lower,upper=decision.upper,status=decision.status))
    return dict(model_version=version,predictions=2000,reviews=review_budget*10,
                warmup=2000,seed=77,skip_after_warmup=skip_after_warmup,dataset=source,drop_date=drop_date,reverse_after_block=5 if reverse else None,blocks=summary)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database",default="queuelens.sqlite3")
    parser.add_argument("--reverse",action="store_true")
    parser.add_argument("--output",default="river_pipeline.json")
    parser.add_argument("--dataset",choices=["sea","elec2"],default="sea")
    parser.add_argument("--drop-date",action="store_true")
    parser.add_argument("--skip-after-warmup",type=int,default=0)
    parser.add_argument("--review-budget",type=int,default=20)
    args=parser.parse_args()
    result=run(args.database,args.reverse,args.dataset,args.drop_date,args.skip_after_warmup,args.review_budget)
    Path(args.output).write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
if __name__=="__main__":
    main()
