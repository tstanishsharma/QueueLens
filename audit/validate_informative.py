"""Additional prespecified non-vacuity and deliberately violated-assumption checks."""
from dataclasses import asdict,replace
from pathlib import Path
import json
from queuelens.simulator import Scenario,simulate
from queuelens.engine import implementation
from validate_research import upper_one_sided

root=Path(__file__).resolve().parent
cases=[Scenario(name='informative_census',population=120,budget=120,initial_error=.02,later_error=.7,
                correct_rate=.1,error_rate=5,looks=3),
       Scenario(name='informative_sample',population=240,budget=120,initial_error=.02,later_error=.7,
                correct_rate=.1,error_rate=5,looks=3)]
seeds=list(range(8100,8200))
(root/'informative-protocol.json').write_text(json.dumps(dict(cases=[asdict(c) for c in cases],seeds=seeds,
    implementation=implementation(),purpose='Non-vacuity checks at sufficient sample sizes; no changes to inference or tuning'),indent=2))
summary=[]
with (root/'informative-runs.jsonl').open('w') as stream:
 for case in cases:
  failures=wrong=decisions=abstentions=0
  for seed in seeds:
   out=simulate(replace(case,seed=seed));stream.write(json.dumps(out,separators=(',',':'))+'\n');stream.flush()
   failures+=not out['all_intervals_cover'];wrong+=out['any_wrong_decision'];decisions+=len(out['decisions'])
   abstentions+=sum(d['status'] not in ('alert','within_limit') for d in out['decisions'])
   if not out['replays']:raise RuntimeError('Replay failure')
  record=dict(scenario=case.name,runs=len(seeds),runs_with_any_miscoverage=failures,
    runs_with_any_wrong_decision=wrong,decisions=decisions,abstentions=abstentions,
    miscoverage_upper95=upper_one_sided(failures,len(seeds)),wrong_decision_upper95=upper_one_sided(wrong,len(seeds)))
  summary.append(record);print(json.dumps(record),flush=True)
# Intentionally incorrect rates: the observed subset can fit a healthy-model
# explanation even though most errors are stuck. This must stay in the release.
violated=simulate(Scenario(name='false_rate_model',seed=991,population=600,budget=600,cohorts=1,looks=3,
    initial_error=.8,delay='misspecified',correct_rate=.22314355131420976,error_rate=10,gamma=None))
(root/'false-assumption-counterexample.json').write_text(json.dumps(violated,indent=2))
(root/'informative-results.json').write_text(json.dumps(dict(scenarios=summary,
    false_assumption=dict(any_miscoverage=not violated['all_intervals_cover'],any_wrong_decision=violated['any_wrong_decision']),
    interpretation='Run-level event checks. Exact one-sided binomial upper endpoints quantify Monte Carlo uncertainty, not a proof of validity.'),indent=2))
print('False assumption counterexample:',not violated['all_intervals_cover'],violated['any_wrong_decision'],flush=True)
