"""Exploratory paired bootstrap intervals, resampling entire synthetic seeds."""
import csv
import json
from pathlib import Path
from random import Random
from statistics import mean

def main():
    root=Path(__file__).parent
    with (root/"adaptive_comparison.csv").open() as f:
        records=list(csv.DictReader(f))
    lookup={(r["regime"],int(r["seed"]),r["policy"]):float(r["squared_error"]) for r in records}
    if len(lookup)!=len(records):
        raise ValueError("Duplicate paired records")
    output=[]
    rng=Random(879)
    for regime in sorted({r["regime"] for r in records}):
        seeds=sorted({int(r["seed"]) for r in records if r["regime"]==regime})
        for comparator in ("uniform","balanced_prediction"):
            deltas=[lookup[regime,s,"adaptive"]-lookup[regime,s,comparator] for s in seeds]
            draws=sorted(mean(rng.choices(deltas,k=len(deltas))) for _ in range(5000))
            # Pointwise percentile intervals. Comparisons were chosen during development.
            result=dict(regime=regime,comparator=comparator,seeds=len(seeds),
                        mse_difference=mean(deltas),lower95=draws[125],upper95=draws[4874])
            output.append(result)
            print(result)
    (root/"adaptive_intervals.json").write_text(json.dumps(dict(
        bootstrap_seed=879,resamples=5000,method="paired seed percentile",
        multiple_comparison_adjustment=False,comparisons=output),indent=2))
if __name__=="__main__":
    main()
