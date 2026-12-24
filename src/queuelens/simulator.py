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

def main():
    import argparse,json
    from pathlib import Path
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed',type=int,default=0)
    parser.add_argument('--population',type=int,default=80)
    parser.add_argument('--budget',type=int,default=16)
    parser.add_argument('--cohorts',type=int,default=2)
    parser.add_argument('--looks',type=int,default=5)
    parser.add_argument('--initial-error',type=float,default=.1)
    parser.add_argument('--later-error',type=float,default=.65)
    parser.add_argument('--correct-rate',type=float,default=.5)
    parser.add_argument('--error-rate',type=float,default=.1)
    parser.add_argument('--delay',choices=['exponential','heavy','never','shared_outage','misspecified'],default='exponential')
    parser.add_argument('--independent',action='store_true',help='Assert independent conditional completion for this scenario')
    parser.add_argument('--known-exponential-model',action='store_true',help='Supply the true exponential simulator model, or deliberately violate it with misspecified')
    parser.add_argument('--adaptive-allocation',action='store_true')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if not 1<=args.population<=10000 or not 0<=args.budget<=min(1000,args.population) or args.cohorts<1 or args.looks<1:
        parser.error('Require a positive population/cohort/look count and a feasible budget of at most 1000')
    if not 0<=args.initial_error<=1 or not 0<=args.later_error<=1 or min(args.correct_rate,args.error_rate)<0:
        parser.error('Invalid error probability or completion rate')
    if args.known_exponential_model and args.delay not in ('exponential','misspecified'):
        parser.error('The known exponential model does not describe this delay scenario')
    out=simulate(Scenario(seed=args.seed,population=args.population,budget=args.budget,cohorts=args.cohorts,looks=args.looks,
        initial_error=args.initial_error,later_error=args.later_error,delay=args.delay,correct_rate=args.correct_rate,
        error_rate=args.error_rate,response_contract='conditionally_independent' if args.independent else 'arbitrary',
        known_rates=args.known_exponential_model,adaptive_allocation=args.adaptive_allocation))
    encoded=json.dumps(out,indent=2)
    if args.output:args.output.write_text(encoded+'\n');print(args.output)
    else:print(encoded)

if __name__=='__main__':main()
