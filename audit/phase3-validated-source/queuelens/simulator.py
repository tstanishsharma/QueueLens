"""Isolated synthetic event oracle for engineering validation, not a dataset benchmark."""
from dataclasses import dataclass,asdict
from datetime import datetime,timezone,timedelta
from heapq import heappush,heappop
from random import Random
from tempfile import TemporaryDirectory
from .engine import ResearchEngine
from .eventlog import PredictionEvent,LabelEvent

@dataclass(frozen=True)
class Scenario:
    name: str='known_delay'
    seed: int=0
    population: int=80
    budget: int=16
    cohorts: int=2
    looks: int=5
    initial_error: float=.1
    later_error: float=.65
    delay: str='exponential'
    correct_rate: float=.5
    error_rate: float=.1
    response_contract: str='conditionally_independent'
    known_rates: bool=True
    gamma: float|None=None
    adaptive_allocation: bool=False
    arrival_model: bool=True
    anytime: bool=True
    correction: bool=True

def simulate(scenario:Scenario):
    s=scenario
    if s.delay not in ('exponential','heavy','never','shared_outage','misspecified'):raise ValueError('Unknown simulator delay')
    rng=Random(s.seed);clock=[datetime(2030,1,1,tzinfo=timezone.utc)]
    queue=[];truth={};truth_by_cohort={};out=[];cover=True;wrong=False;replays=True
    config=dict(review_budget=s.budget,family_budget=s.cohorts*s.budget,look_seconds=1,
        response_contract=s.response_contract,completion_rates={'*':(s.correct_rate,s.error_rate)} if s.known_rates else {},
        gamma=s.gamma,seed=100000+s.seed,decision_allocation_enabled=s.adaptive_allocation,
        arrival_model_enabled=s.arrival_model,anytime_enabled=s.anytime,delay_correction_enabled=s.correction,
        forecast_bins=3,allocation_replicates=2,allocation_search_limit=16)
    # Oracle labels/delays never enter the monitor's configuration or metadata.
    with TemporaryDirectory() as folder,ResearchEngine(folder+'/db',clock=lambda:clock[0]) as engine:
        engine.register('simulation',config)
        def deliver():
            while queue and queue[0][0]<=clock[0]:
                due,event_id=heappop(queue)
                engine.record_label(LabelEvent('sim',event_id,due,truth[event_id]))
        for b in range(s.cohorts):
            ids=[];losses={}
            for i in range(s.population):
                event_id=f'{b}-{i}';pred=i%2
                z=int(rng.random()<(s.initial_error if b==0 else s.later_error))
                truth[event_id]=pred^z;losses[event_id]=z;ids.append(event_id)
                engine.record_prediction(PredictionEvent('sim',event_id,clock[0],.9 if pred else .1,{}))
            cid=str(b);truth_by_cohort[cid]=sum(losses.values())/s.population
            cohort=engine.admit('simulation',cid,'sim',ids)
            for unit in cohort['allocation']['candidates']:
                if not unit['selected']:continue
                z=losses[unit['event_id']];rate=s.error_rate if z else s.correct_rate
                if s.delay=='never' or rate==0:continue
                if s.delay=='heavy':delay=rng.paretovariate(.6)*2
                elif s.delay=='shared_outage':delay=1000
                elif s.delay=='misspecified':delay=1000 if z else .01
                else:delay=rng.expovariate(rate)
                heappush(queue,(clock[0]+timedelta(seconds=delay),unit['event_id']))
            for k in range(1,s.looks+1):
                clock[0]+=timedelta(seconds=1);deliver()
                if not s.anytime and k!=1:continue
                issued=engine.issue('simulation',cid,k);ci=issued['result'];target=truth_by_cohort[cid]
                inside=ci['lower']<=target<=ci['upper'];cover=cover and inside
                incorrect=(ci['status']=='alert' and target<=config.get('threshold',.3)) or (ci['status']=='within_limit' and target>config.get('threshold',.3))
                wrong=wrong or incorrect
                out.append(dict(cohort=cid,look=k,true_error=target,lower=ci['lower'],upper=ci['upper'],
                    status=ci['status'],pending=ci['pending'],mode=ci.get('mode'),covered=inside))
            # Each last decision must replay from its immutable snapshot.
            replays=replays and engine.replay_decision(issued['sequence'])['reproduced']
        family=engine.status_protocol('simulation')
        return dict(scenario=asdict(s),all_intervals_cover=cover,any_wrong_decision=wrong,replays=replays,
            review_spend=family['family_spent'],decisions=out,
            assumptions_intentionally_violated=s.delay=='misspecified' or (s.delay=='shared_outage' and s.response_contract!='arbitrary'))
