"""Offline audit simulation. pip install river==0.27.0. No test labels in selection."""
from river import datasets, linear_model, preprocessing, drift
from itertools import islice
import random, statistics, heapq, csv, sys

def records(source):
    model = preprocessing.StandardScaler() | linear_model.LogisticRegression()
    data = datasets.Elec2() if source=='Elec2' else datasets.synth.SEA(seed=77)
    rows=[]
    for t,(x,y) in enumerate(islice(data,12000)):
        if t<2000:
            model.learn_one(x,y)
            continue
        p=model.predict_proba_one(x).get(True,0.5)
        # Intentional reversal in synthetic data only
        y=bool(y) ^ (source=='SEA' and t>=7000)
        rows.append((p,int((p>=.5)!=y)))
    assert len(rows)==10000
    return rows

def replay(rows,policy,seed,shift):
    rng=random.Random(seed)
    detector=drift.ADWIN(clock=1)
    pending=[]; seen=set(); alarms=[]; errors=[]; peak=0
    for start in range(0,len(rows),20):
        now=start+19
        while pending and pending[0][0]<=now:
            due,i=heapq.heappop(pending)
            assert i not in seen and i<=due<=now
            seen.add(i)
            errors.append(rows[i][1])
            detector.update(errors[-1])
            if detector.drift_detected: alarms.append(now)
        candidates=list(range(start,start+20))
        sample=rng.sample(candidates,2)
        if policy=='margin':
            sample=sorted(candidates,key=lambda i:abs(rows[i][0]-.5))[:2]
        for i in sample:
            slow=shift and i>=5000 and rows[i][0]>=.5
            heapq.heappush(pending,(now+(400 if slow else 20),i))
        peak=max(peak,len(pending))
    assert len(seen)+len(pending)==1000
    return [len(seen),peak,round(statistics.mean(errors),5),len(alarms),next((t for t in alarms if t>=5000),'NA')]
if __name__=='__main__':
    out=csv.writer(sys.stdout)
    out.writerow('source policy delay_shift seed full_error returned peak_pending observed_error alarms first_after_5000'.split())
    for source in ('SEA','Elec2'):
        rows=records(source)
        for policy in ('random','margin'):
            for shift in (False,True):
                for seed in (range(10) if policy=='random' else [0]):
                    out.writerow([source,policy,shift,seed,statistics.mean(e for p,e in rows),*replay(rows,policy,seed,shift)])
