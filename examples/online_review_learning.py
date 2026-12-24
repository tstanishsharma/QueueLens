"""Closed review-feedback learning experiment with bounded pending reviews.

Current-block audit selection occurs after its predictions. The classifier can
learn from previously selected labels only after their scheduled arrival.
Use single-batch estimates for this adaptive learner.
"""
from datetime import datetime,timezone,timedelta
from heapq import heappush,heappop
from itertools import islice
import json
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from river import datasets,linear_model,preprocessing
from queuelens import PredictionEvent,LabelEvent
from queuelens.store import AuditStore

def run(path,learn,policy="uniform"):
    model=preprocessing.StandardScaler() | linear_model.LogisticRegression()
    stream=iter(datasets.synth.SEA(seed=606))
    for x,y in islice(stream,2000):model.learn_one(x,y)
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    pending=[]
    updates=0
    peak=0
    losses=[]
    request_count=0
    with AuditStore(path) as store:
        def flush(tick):
            nonlocal updates
            while pending and pending[0][0]<=tick:
                due,event_id,x,y=heappop(pending)
                store.record_label(LabelEvent("learner",event_id,start+timedelta(seconds=due),int(y)))
                if learn:
                    model.learn_one(x,y)
                    updates+=1
        for block in range(10):
            candidates=[]
            truth={}
            examples={}
            for index,(x,y) in enumerate(islice(stream,100)):
                tick=block*100+index
                flush(tick)
                # Deliberate reversal tests adaptation to previously unseen outcomes.
                label=bool(y) ^ (block>=5)
                probability=model.predict_proba_one(x).get(True,.5)
                event_id=f"{block}-{index}"
                store.record_prediction(PredictionEvent("learner",event_id,
                    start+timedelta(seconds=tick),probability,
                    {"input":{str(k):v for k,v in x.items()},"prior_review_updates":updates}))
                truth[event_id]=label
                examples[event_id]=x
                candidates.append(event_id)
                losses.append(int((probability>=.5)!=label))
            request_tick=block*100+99
            if policy=="adaptive":
                draw=store.create_adaptive_block("learner",str(block),candidates,
                    start+timedelta(seconds=request_tick),20,seed=800+block,horizon_seconds=20)
            else:
                draw=store.create_block("learner",str(block),candidates,
                    start+timedelta(seconds=request_tick),20,seed=800+block,policy=policy)
            if len(pending)+len(draw)>40:
                raise RuntimeError("Pending review capacity reached")
            for audit in draw:
                heappush(pending,(request_tick+20,audit.event_id,
                                 examples[audit.event_id],truth[audit.event_id]))
            request_count+=len(draw)
            peak=max(peak,len(pending))
        flush(2000)
        count=store._db.execute("SELECT COUNT(*) FROM labels").fetchone()[0]
    assert request_count==200 and count==200
    assert updates==(200 if learn else 0)
    return dict(policy=policy,learn_from_reviews=learn,requested=request_count,labels_received=count,
                review_training_updates=updates,peak_pending=peak,
                error_before_reversal=sum(losses[:500])/500,
                error_after_reversal=sum(losses[500:])/500,
                warmup_examples=2000,evaluation_predictions=1000)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy",choices=["uniform","balanced_prediction","adaptive"],default="uniform")
    args=parser.parse_args()
    with TemporaryDirectory() as directory:
        report=[run(str(Path(directory)/f"{mode}.db"),mode,args.policy) for mode in (False,True)]
    destination=Path(__file__).resolve().parents[1]/"experiments"/f"online_review_learning_{args.policy}.json"
    destination.write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
