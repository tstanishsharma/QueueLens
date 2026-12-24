"""Compare four regimes at two fixed budgets and change sizes."""
import csv
from pathlib import Path
from statistics import mean
from block_benchmark import run

def main():
    path = Path(__file__).with_name("stress_results.csv")
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["seed","changed","delay","budget","changed_error","method",
                         "false_blocks","missed","delay_blocks","abstention"])
        for changed, delay in [(False,False),(False,"correct_only"),
                               (True,False),(True,"correct_only")]:
            for budget, error in [(20,.45),(100,.7)]:
                for method in ["returned_error","bounded"]:
                    results = [run(seed,changed,delay,method,budget,error) for seed in range(30)]
                    for seed, result in enumerate(results):
                        writer.writerow([seed,changed,delay,budget,error,method,*result])
                    print(changed,delay,budget,error,method,
                          "false",sum(r[0] for r in results),
                          "missed",sum(r[1] for r in results),
                          "abstention",round(mean(r[3] for r in results),3),flush=True)
if __name__ == "__main__":
    main()
