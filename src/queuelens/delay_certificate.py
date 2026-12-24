"""Pure conservative count inversion under explicit completion assumptions.

A forecast never enters certification. Counts condition on the selected set and
immutable losses. Response bounds need independent (possibly heterogeneous)
completion indicators at each predetermined age. Arbitrary delay uses only the
fixed-draw completion envelope. See audit/PHASE_1_DESIGN.md for the proof.
"""
from math import exp,expm1,isfinite,log,nextafter,sqrt,inf
from .anytime import allowances

ALGORITHM='delay-count-hoeffding-v1'

def _out(value,up):
    if value in (0.,1.):return value
    return nextafter(value,inf if up else -inf)

def decision(lower,upper,threshold):
    return 'alert' if lower>threshold else 'within_limit' if upper<=threshold else 'insufficient_evidence'

def response_band(total,returned,log_delta):
    if type(total) is not int or type(returned) is not int or not 0<=returned<=total:
        raise ValueError('Impossible response count')
    if total==0:return (0.,1.)
    radius=sqrt(total*(log(2)-log_delta)/2)
    return (max(0.,nextafter((returned-radius)/total,-inf)),
            min(1.,nextafter((returned+radius)/total,inf)))

def feasible_counts(n,k1,k0,log_delta,gamma=None,bands=((0.,1.),(0.,1.))):
    if any(type(x) is not int for x in (n,k1,k0)) or min(n,k1,k0)<0 or k1+k0>n:
        raise ValueError('Invalid censored counts')
    if not isfinite(log_delta) or log_delta>=0:
        raise ValueError('Response allowance must have finite negative log')
    if gamma is not None and (not isfinite(gamma) or gamma<1):
        raise ValueError('Gamma must be at least one, or None for infinity')
    for lo,hi in bands:
        if not isfinite(lo) or not isfinite(hi) or not 0<=lo<=hi<=1:
            raise ValueError('Completion probability bands must be ordered in [0,1]')
    result=[]
    for m in range(k1,n-k0+1):
        c0=response_band(n-m,k0,log_delta);c1=response_band(m,k1,log_delta)
        l0,u0=max(c0[0],bands[0][0]),min(c0[1],bands[0][1])
        l1,u1=max(c1[0],bands[1][0]),min(c1[1],bands[1][1])
        if l0>u0 or l1>u1:continue
        if gamma is None or (l1<=nextafter(gamma*u0,inf) and l0<=nextafter(gamma*u1,inf)):
            result.append(m)
    return result

def rate_bands(config,h,age):
    rates=config.get('completion_rates',{}).get(h,config.get('completion_rates',{}).get('*'))
    if rates is None:return ((0.,1.),(0.,1.))
    values=[-expm1(-rate*age) for rate in rates]
    return tuple((max(0.,nextafter(g,-inf)),min(1.,nextafter(g,inf))) for g in values)

def _interval(snapshot,gamma,*,use_response=True):
    cfg=snapshot['config'];groups=snapshot['groups'];history=snapshot['history']
    population=sum(g['population'] for g in groups.values())
    if not population:return dict(lower=0.,upper=1.,feasible={},conflict=False)
    lower=upper=0.;sets={}
    for h,g in groups.items():
        n=g['sample'];N=g['population']
        if n==0:return dict(lower=0.,upper=1.,feasible={},conflict=False)
        possible=set(range(n+1))
        for look in history:
            k1,k0=look['counts'][h]
            possible.intersection_update(range(k1,n-k0+1))
            if use_response:
                a=allowances(cfg['alpha'],snapshot['version_index'],snapshot['cohort_index'],look['index'],len(groups))
                possible.intersection_update(feasible_counts(n,k1,k0,a['log_response'],gamma,
                    rate_bands(cfg,h,look['age_seconds'])))
        if not possible:return dict(lower=0.,upper=1.,feasible={},conflict=True)
        sets[h]=sorted(possible)
        a=allowances(cfg['alpha'],snapshot['version_index'],snapshot['cohort_index'],1,len(groups))
        radius=0. if n==N else min(1.,sqrt((log(2*len(groups))-a['log_selection'])/(2*n)))
        lo=max(0.,_out(min(possible)/n-radius,False));hi=min(1.,_out(max(possible)/n+radius,True))
        lower+=N/population*lo;upper+=N/population*hi
    return dict(lower=max(0.,_out(lower,False)),upper=min(1.,_out(upper,True)),feasible=sets,conflict=False)

def _validate(snapshot):
    from .config import ProtocolConfig
    ProtocolConfig.model_validate(snapshot['config'])
    if type(snapshot['version_index']) is not int or type(snapshot['cohort_index']) is not int:
        raise ValueError('Protocol/cohort indices must be integers')
    if min(snapshot['version_index'],snapshot['cohort_index'])<1:raise ValueError('Positive spending indices required')
    groups=snapshot['groups'];prior=0;previous_counts=None
    for g in groups.values():
        if any(type(g[key]) is not int for key in ('population','sample')) or not 0<=g['sample']<=g['population']:
            raise ValueError('Invalid stratum population/sample size')
    for look in snapshot['history']:
        if type(look['index']) is not int or look['index']<=prior:raise ValueError('Look indices must increase')
        prior=look['index']
        if look['age_seconds']!=look['index']*snapshot['config']['look_seconds']:
            raise ValueError('Look age differs from its predetermined grid')
        if set(look['counts'])!=set(groups):raise ValueError('Count strata differ from design')
        for h,c in look['counts'].items():
            if len(c)!=2 or any(type(x) is not int or x<0 for x in c) or sum(c)>groups[h]['sample']:
                raise ValueError('Impossible returned counts')
            if previous_counts and any(x<y for x,y in zip(c,previous_counts[h])):
                raise ValueError('Immutable returned counts cannot decrease')
        previous_counts=look['counts']

def evaluate(snapshot,include_frontier=True):
    _validate(snapshot)
    cfg=snapshot['config'];history=snapshot['history']
    pending=sum(g['sample'] for g in snapshot['groups'].values())
    if history:pending-=sum(sum(c) for c in history[-1]['counts'].values())
    enabled=cfg['delay_correction_enabled'] and cfg['response_contract']=='conditionally_independent'
    base=_interval(snapshot,None,use_response=False)
    interval=_interval(snapshot,cfg['gamma']) if enabled else base
    conflict=interval['conflict']
    if conflict:interval=dict(lower=0.,upper=1.,feasible={},conflict=True)
    status=decision(interval['lower'],interval['upper'],cfg['threshold'])
    if conflict:status='assumption_conflict'
    mode='delay_sensitivity' if enabled else 'baseline_completion_envelope'
    reason=('Completion bands and observed counts have no compatible latent error count' if conflict else
            'Delay correction disabled' if not cfg['delay_correction_enabled'] else
            'Arbitrary/dependent completion: no delay-based tightening' if not enabled else
            'Count inversion under the declared independent-completion and probability-ratio assumptions')
    # Only a model-conditional point is identifiable with externally asserted rates.
    point=None
    if enabled and history and cfg.get('completion_rates'):
        total=sum(g['population'] for g in snapshot['groups'].values());terms=[]
        for h,g in snapshot['groups'].items():
            rate=cfg['completion_rates'].get(h,cfg['completion_rates'].get('*'))
            if not rate or not g['sample']:break
            G=-expm1(-rate[1]*history[-1]['age_seconds'])
            if G<=0:break
            terms.append(g['population']/total*history[-1]['counts'][h][0]/(g['sample']*G))
        else:point=sum(terms) if total else None
    basis='User-asserted true completion-rate model; never a fitted-forecast guarantee'
    if history and all(g['sample']>0 and sum(history[-1]['counts'][h])==g['sample'] for h,g in snapshot['groups'].items()) and snapshot['groups']:
        total=sum(g['population'] for g in snapshot['groups'].values())
        point=sum(g['population']/total*history[-1]['counts'][h][0]/g['sample'] for h,g in snapshot['groups'].items()) if total else None
        basis='Complete reviewed sample with exact design weights'
    if conflict:point=None
    frontier=None
    if enabled and include_frontier and history and not conflict:
        at_one=_interval(snapshot,1.)
        target=decision(at_one['lower'],at_one['upper'],cfg['threshold']) if not at_one['conflict'] else 'assumption_conflict'
        if target in ('alert','within_limit'):
            unlimited=base
            if not unlimited['conflict'] and decision(unlimited['lower'],unlimited['upper'],cfg['threshold'])==target:
                frontier=dict(value=None,kind='unbounded',decision=target)
            else:
                cap=cfg['frontier_cap'];at_cap=_interval(snapshot,cap)
                if not at_cap['conflict'] and decision(at_cap['lower'],at_cap['upper'],cfg['threshold'])==target:
                    frontier=dict(value=cap,kind='at_least_cap',decision=target)
                else:
                    lo,hi=1.,cap
                    for _ in range(30):
                        mid=(lo+hi)/2;ci=_interval(snapshot,mid)
                        if not ci['conflict'] and decision(ci['lower'],ci['upper'],cfg['threshold'])==target:lo=mid
                        else:hi=mid
                    frontier=dict(value=lo,kind='lower_bound_on_frontier',decision=target)
    rate_note='; supplied exponential completion-rate bands must be correct' if cfg.get('completion_rates') else ''
    return dict(algorithm=ALGORITHM,mode=mode,status=status,lower=interval['lower'],upper=interval['upper'],
        pending=pending,raw_model_conditional_estimate=point,estimate_identified=point is not None,
        estimate_basis=basis if point is not None else 'Not point identified under the supplied assumptions',
        reason=reason,gamma=cfg['gamma'] if enabled else None,frontier=frontier,
        completion_band_source='user_asserted_exponential' if enabled and cfg.get('completion_rates') else 'unrestricted',
        assumption=('Independent completion indicators conditional on frozen history, selection and immutable losses; completion-probability ratio bound'+rate_note) if enabled else 'Honest fixed draw, accurate immutable labels; arbitrary completion process',
        baseline_lower=base['lower'],baseline_upper=base['upper'],feasible_counts=interval['feasible'],
        guarantee='Simultaneous family coverage under the recorded assumptions and spending plan',
        threshold=cfg['threshold'])
