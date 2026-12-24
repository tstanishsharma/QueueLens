"""ADWIN comparator using the same budget, streams and arrival timestamps."""
from pathlib import Path
from statistics import mean
import csv
from block_benchmark import run

def main():
    results=[]
    for changed in (False,True):
        for delay in (False,"correct_only"):
            for method in ("returned_error","rolling_kl","adwin"):
                subset=[]
                for seed in range(2000,2030):
                    result=run(seed,changed,delay,method,20,.45,5)
                    subset.append(result)
                    results.append([seed,changed,delay,method,*result])
                print(changed,delay,method,"false checks",sum(r[0] for r in subset),
                      "missed",sum(r[1] for r in subset),
                      "abstention",round(mean(r[3] for r in subset),3),flush=True)
    with Path(__file__).with_name("adwin_comparison.csv").open("w",newline="") as stream:
        writer=csv.writer(stream)
        writer.writerow(["seed","changed","delay","method","false_checks","missed","delay_blocks","abstention"])
        writer.writerows(results)
if __name__=="__main__":
    main()
