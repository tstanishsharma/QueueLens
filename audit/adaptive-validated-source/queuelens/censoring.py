"""Advisory discrete survival forecasts using completed AND censored durations."""
from math import ceil

def fit(records,*,step,bins):
    if step<=0 or bins<1:raise ValueError('Positive bin width and horizon required')
    result={}
    groups=sorted({r['stratum'] for r in records}|{'all','predicted_class=0','predicted_class=1'})
    for h in groups:
        rows=records if h=='all' else [r for r in records if r['stratum']==h]
        hazard=[];exposure=[];events=[]
        for k in range(1,bins+1):
            end=k*step
            returned=sum(r['completed'] and max(1,ceil(r['duration']/step))==k for r in rows)
            survived=sum(r['duration']>=end and (not r['completed'] or max(1,ceil(r['duration']/step))>k) for r in rows)
            trials=returned+survived
            hazard.append((returned+.5)/(trials+1))
            exposure.append(trials);events.append(returned)
        survival=1.;cdf=[]
        for value in hazard:survival*=1-value;cdf.append(1-survival)
        observed=[r['error'] for r in rows if r.get('error') is not None]
        result[h]=dict(hazards=hazard,cdf=cdf,tail_mass=survival,exposure=exposure,events=events,
            error_forecast=(sum(observed)+1)/(len(observed)+2),records=len(rows))
    return dict(model='censored-discrete-hazard-beta-half-v1',step=step,bins=bins,groups=result,
                role='Advisory forecast only; returned-outcome composition may be biased')

def constant(*,step,bins):
    return dict(model='constant-advisory-v1',step=step,bins=bins,groups={h:dict(
        hazards=[.5]*bins,cdf=[1-.5**k for k in range(1,bins+1)],tail_mass=.5**bins,
        error_forecast=.5,records=0) for h in ('all','predicted_class=0','predicted_class=1')},
        role='Advisory fixed forecast; not a completion-probability contract')
