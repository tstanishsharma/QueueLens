"""Small design check. Only the simulation harness sees all outcomes."""
from pilot import records
import random, statistics, sys, csv

def replay(rows, seed, shifted, policy):
    rng=random.Random(seed)
    log=[]
    for start in range(0,len(rows),100):
        block=list(range(start,start+100))
        groups=[[i for i in block if int(rows[i][0]>=.5)==g] for g in [0,1]]
        groups=[g for g in groups if g]
        if policy=='uniform':
            groups=[block]
        if policy=='margin':
            groups=[sorted(block,key=lambda i:abs(rows[i][0]-.5))[:10]]
        k=min(len(groups[0]),max(10-len(groups[-1]),5)) if len(groups)==2 else 10
        for g,n in zip(groups,[k,10-k]):
            assert 0<n<=len(g)
            for i in rng.sample(g,n):
                delay=400 if shifted and i>=5000 and rows[i][0]>=.5 else 20
                log.append((i,start+99+delay,len(g)/n))
    assert len(log)==len(set(i for i,t,w in log))==1000
    recent=[];mature=[]
    for end in range(5999,9600,500):
        target=statistics.mean(y for p,y in rows[end-999:end+1])
        for wait,errors in [(100,recent),(400,mature)]:
            returned=[(i,w) for i,t,w in log if end-1000<i<=end and t<=end+wait]
            if not returned:continue
            if wait==400 and policy!='margin':
                assert abs(sum(w for i,w in returned)-1000)<1e-6
            est=sum(rows[i][1]*w for i,w in returned)/sum(w for i,w in returned)
            errors.append(abs(est-target))
    return [statistics.mean(a) if a else 'NA' for a in [recent,mature]]
if __name__=='__main__':
    w=csv.writer(sys.stdout); w.writerow(['source','policy','shift','seed','mae100','mae400'])
    for source in ['SEA','Elec2']:
        rows=records(source)
        for policy in ['uniform','margin','stratified']:
            for shift in [False,True]:
                for seed in range(10 if policy!='margin' else 1):
                    w.writerow([source,policy,shift,seed,*replay(rows,seed,shift,policy)])
