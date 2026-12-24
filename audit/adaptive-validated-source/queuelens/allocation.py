"""Pre-label acquisition by predicted unresolved decision time, with exact marginals."""
import hashlib
from random import Random
from .delay_certificate import evaluate

def derived_seed(seed,*parts):
    raw='|'.join([str(seed),*map(str,parts)]).encode()
    return int.from_bytes(hashlib.sha256(raw).digest()[:8],'big')

def allocate(rows,budget,config,forecast,*,version_index,cohort_index,seed):
    if type(budget) is not int or not 0<=budget<=len(rows):raise ValueError('Infeasible review budget')
    ids=[r['event_id'] for r in rows]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate population membership')
    stratified=config['decision_allocation_enabled'] and budget>=2
    groups={}
    for row in sorted(rows,key=lambda r:r['event_id']):
        h=f"predicted_class={int(row['probability']>=.5)}" if stratified else 'all'
        groups.setdefault(h,[]).append(row['event_id'])
    keys=sorted(groups)
    if not keys:return dict(candidates=[],groups={},quota={},objective=None,search='empty',evaluated=[])
    N={h:len(groups[h]) for h in keys}
    if len(keys)==1:
        choices=[{keys[0]:budget}]
    else:
        left,right=keys
        choices=[{left:i,right:budget-i} for i in range(max(1,budget-N[right]),min(N[left],budget-1)+1)]
    def objective(quota):
        if not budget:return float(config['forecast_bins']*config['look_seconds'])
        values=[]
        for rep in range(config['allocation_replicates']):
            simulated={}
            for h in keys:
                f=forecast['groups'][h];rng=Random(derived_seed(seed,'objective',rep,h))
                # Reuse the same prefix of random draws across candidate quotas.
                simulated[h]=[(rng.random()<f['error_forecast'],rng.random()) for _ in range(quota[h])]
            history=[];unresolved=0
            for k in range(1,config['forecast_bins']+1):
                counts={}
                for h in keys:
                    cdf=forecast['groups'][h]['cdf'][k-1]
                    rates=config.get('completion_rates',{}).get(h,config.get('completion_rates',{}).get('*'))
                    if rates:
                        from math import expm1
                        g0,g1=[-expm1(-r*k*config['look_seconds']) for r in rates]
                    else:g0=g1=cdf
                    counts[h]=[sum(z and u<=g1 for z,u in simulated[h]),sum(not z and u<=g0 for z,u in simulated[h])]
                history.append(dict(index=k,age_seconds=k*config['look_seconds'],counts=counts))
                snap=dict(config=config,version_index=version_index,cohort_index=cohort_index,
                          groups={h:dict(population=N[h],sample=quota[h]) for h in keys},history=history)
                ci=evaluate(snap,include_frontier=False)
                unresolved+=ci['status'] not in ('alert','within_limit')
            values.append(unresolved*config['look_seconds'])
        return sum(values)/len(values)
    # Exhaustive for a small feasible space; a declared deterministic candidate
    # subset otherwise. Never describe the restricted search as globally optimal.
    search='exhaustive_quota_search'
    limit=config['allocation_search_limit']
    if len(choices)>limit:
        search='restricted_even_quota_search'
        if limit==1:choices=[choices[len(choices)//2]]
        else:choices=[choices[round(i*(len(choices)-1)/(limit-1))] for i in range(limit)]
    scored=[]
    if config['decision_allocation_enabled']:
        scored=[dict(quota=q,objective=objective(q)) for q in choices]
        chosen=min(scored,key=lambda v:(v['objective'],sum((v['quota'][h]/budget-N[h]/len(rows))**2 for h in keys) if budget else 0,tuple(v['quota'][h] for h in keys)))
    else:chosen=dict(quota=choices[0],objective=None);search='uniform_srs'
    selected=set()
    for h in keys:
        selected.update(Random(derived_seed(seed,'draw',h)).sample(groups[h],chosen['quota'][h]))
    candidates=[dict(event_id=i,stratum=h,probability=chosen['quota'][h]/N[h] if budget else None,
                     selected=i in selected) for h in keys for i in groups[h]]
    assert sum(c['selected'] for c in candidates)==budget
    return dict(candidates=candidates,groups={h:dict(population=N[h],sample=chosen['quota'][h]) for h in keys},
                quota=chosen['quota'],objective=chosen['objective'],search=search,evaluated=scored,
                objective_description='Forecast restricted mean unresolved time; advisory, no global optimality guarantee',
                tie_break='Closest proportional allocation, then stable quota order',
                completion_forecast_basis='Asserted rate model when supplied; otherwise censored marginal forecast')
