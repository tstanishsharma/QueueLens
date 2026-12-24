"""Frozen synthetic correctness checks; no dataset or method performance comparisons."""
import argparse,json,math
from dataclasses import asdict,replace
from pathlib import Path
from datetime import datetime,timezone
from queuelens.simulator import Scenario,simulate
from queuelens.engine import implementation

CASES=[
 Scenario(name='known_outcome_delay',correct_rate=.5,error_rate=.1),
 Scenario(name='heavy_delay',delay='heavy',known_rates=False,gamma=None),
 Scenario(name='never_returned',delay='never',known_rates=False,gamma=None),
 Scenario(name='tiny_budget',budget=1,known_rates=False,gamma=None),
 Scenario(name='rare_errors',initial_error=.005,later_error=.005,correct_rate=.05,error_rate=2),
 Scenario(name='sudden_drift',initial_error=0,later_error=.9,correct_rate=1,error_rate=.2),
 Scenario(name='shared_outage_safe',delay='shared_outage',response_contract='arbitrary',known_rates=False),
 Scenario(name='zero_budget',budget=0,known_rates=False),
]

def upper_one_sided(failures,n,alpha=.05):
    # Exact binomial upper endpoint by inversion, using a stable finite sum.
    if failures==n:return 1.
    def cdf(p):
        if p==0:return 1.
        if p==1:return 0.
        logs=[math.lgamma(n+1)-math.lgamma(k+1)-math.lgamma(n-k+1)+k*math.log(p)+(n-k)*math.log1p(-p) for k in range(failures+1)]
        top=max(logs)
        return math.exp(top)*sum(math.exp(x-top) for x in logs)
    lo,hi=0.,1.
    for _ in range(70):
        mid=(lo+hi)/2
        if cdf(mid)>alpha:lo=mid
        else:hi=mid
    return hi

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--repetitions',type=int,default=100)
    args=parser.parse_args();root=Path(__file__).resolve().parent
    if args.repetitions<1:raise ValueError('Positive repetition count required')
    frozen=dict(seeds=list(range(7000,7000+args.repetitions)),scenarios=[asdict(s) for s in CASES],implementation=implementation(),
                purpose='Engineering coverage/false-decision checks, not cross-dataset benchmarking',family_alpha=.05)
    (root/'phase3-protocol.json').write_text(json.dumps(frozen,indent=2))
    output=[]
    with (root/'phase3-runs.jsonl').open('w') as stream:
        for case in CASES:
            failures=wrong=decisions=abstain=0
            for seed in frozen['seeds']:
                result=simulate(replace(case,seed=seed))
                stream.write(json.dumps(result,separators=(',',':'))+'\n');stream.flush()
                failures+=not result['all_intervals_cover'];wrong+=result['any_wrong_decision']
                decisions+=len(result['decisions']);abstain+=sum(d['status'] not in ('alert','within_limit') for d in result['decisions'])
                if not result['replays'] or result['review_spend']!=case.budget*case.cohorts:raise RuntimeError('Replay or budget invariant failed')
            record=dict(scenario=case.name,runs=args.repetitions,runs_with_any_miscoverage=failures,
                runs_with_any_wrong_decision=wrong,decisions=decisions,abstentions=abstain,
                miscoverage_rate_upper95=upper_one_sided(failures,args.repetitions),
                wrong_decision_rate_upper95=upper_one_sided(wrong,args.repetitions))
            output.append(record);print(json.dumps(record),flush=True)
    # A deliberately false completion-rate assumption is retained as a counterexample.
    violated=simulate(Scenario(name='known_assumption_violation',seed=991,population=600,budget=600,cohorts=1,looks=3,
        initial_error=.8,delay='misspecified',correct_rate=10,error_rate=10,gamma=None))
    (root/'assumption-violation.json').write_text(json.dumps(violated,indent=2))
    report=dict(completed_at=datetime.now(timezone.utc).isoformat(),repetitions_per_scenario=args.repetitions,
        scenarios=output,assumption_violation=dict(miscoverage=not violated['all_intervals_cover'],any_wrong_decision=violated['any_wrong_decision']),
        interpretation='Pointwise Monte Carlo upper bounds for run-level events, not proof or simultaneous bounds across scenarios. Abstention counts retained. Validity remains conditional on the assumptions.',
        no_tuning='Scenario definitions and seeds saved before execution; no parameter selection from observed failure rates.')
    (root/'phase3-results.json').write_text(json.dumps(report,indent=2))
    if any(r['runs_with_any_miscoverage'] or r['runs_with_any_wrong_decision'] for r in output):
        raise SystemExit('A validity check failed; retain artifacts and investigate before release')

if __name__=='__main__':main()
