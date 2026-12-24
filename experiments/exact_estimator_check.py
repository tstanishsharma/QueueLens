"""Enumerate all binary populations, stratified draws and missing-label masks."""
from itertools import product,combinations
from math import isclose
from statistics import mean,pvariance
from pathlib import Path
import json
from queuelens.sampling import AuditSelection
from queuelens.risk import estimate_risk

def main():
    samples=pending_cases=0
    for losses in product((0,1),repeat=6):
        rows=[dict(model_version='v',event_id=str(i),probability=.1 if i<3 else .9,
                   label=int(i>=3)^losses[i]) for i in range(6)]
        estimates=[];variances=[]
        for a,b in product(combinations(range(3),2),combinations(range(3,6),2)):
            selected=a+b
            draw=[AuditSelection(str(i),f"predicted_class={int(i>=3)}",2/3,
                                 'b','balanced_prediction',0) for i in selected]
            full=estimate_risk(rows,draw)
            estimates.append(full.lower)
            variances.append(full.standard_error**2)
            samples+=1
            for mask in product((0,1),repeat=4):
                hidden={str(i) for i,missing in zip(selected,mask) if missing}
                partial=estimate_risk([dict(row,label=None if row['event_id'] in hidden else row['label'])
                                       for row in rows],draw)
                assert partial.lower <= full.lower+1e-12
                assert full.lower <= partial.upper+1e-12
                pending_cases+=1
        assert isclose(mean(estimates),mean(losses),abs_tol=1e-12)
        assert isclose(mean(variances),pvariance(estimates),abs_tol=1e-12)
    result=dict(populations=64,complete_draws=samples,pending_label_cases=pending_cases,
                mean_estimate_matches_population=True,
                mean_estimated_variance_matches_exact_sampling_variance=True,
                pending_bounds_contain_complete_sample_estimate=True,
                scope="Six binary outcomes, two strata of size three, two reviews per stratum")
    Path(__file__).with_name("exact_estimator_check.json").write_text(json.dumps(result,indent=2))
    print(result)

if __name__=="__main__":
    main()
