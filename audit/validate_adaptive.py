"""Current acquisition-policy correctness after deterministic flat-score repair."""
from pathlib import Path
from dataclasses import replace,asdict
import json
from queuelens.simulator import Scenario,simulate
from queuelens.engine import implementation
from validate_research import upper_one_sided
root=Path(__file__).resolve().parent
case=Scenario(name='adaptive_acquisition',population=160,budget=100,cohorts=2,looks=3,initial_error=.02,later_error=.7,
              correct_rate=.1,error_rate=5,adaptive_allocation=True)
seeds=list(range(9200,9300))
(root/'adaptive-protocol.json').write_text(json.dumps(dict(scenario=asdict(case),seeds=seeds,implementation=implementation(),
    reason='Policy tie repair and consistent use of asserted rate models; inference is unchanged'),indent=2))
failed=wrong=decisions=abstentions=0
with (root/'adaptive-runs.jsonl').open('w') as stream:
 for seed in seeds:
  out=simulate(replace(case,seed=seed));stream.write(json.dumps(out,separators=(',',':'))+'\n');stream.flush()
  failed+=not out['all_intervals_cover'];wrong+=out['any_wrong_decision'];decisions+=len(out['decisions'])
  abstentions+=sum(d['status'] not in ('alert','within_limit') for d in out['decisions'])
  if not out['replays']:raise RuntimeError('Adaptive replay failed')
result=dict(runs=len(seeds),runs_with_any_miscoverage=failed,runs_with_any_wrong_decision=wrong,decisions=decisions,
    abstentions=abstentions,miscoverage_upper95=upper_one_sided(failed,len(seeds)),wrong_decision_upper95=upper_one_sided(wrong,len(seeds)))
(root/'adaptive-results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
