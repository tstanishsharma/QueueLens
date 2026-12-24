"""Development sensitivity study on seeds 100–129. Fixed 20-check horizon."""
import csv
from pathlib import Path
from statistics import mean
from block_benchmark import run

def main():
    path = Path(__file__).with_name("window_validation.csv")
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["seed","changed","delay","window","false_checks",
                         "missed","delay_blocks","abstention"])
        for changed, delay in [(False,False),(False,"correct_only"),(True,False),(True,"correct_only")]:
            for window in (3,5,8):
                results = [run(seed,changed,delay,"rolling",20,.45,window)
                           for seed in range(100,130)]
                for seed,result in zip(range(100,130),results):
                    writer.writerow([seed,changed,delay,window,*result])
                delays = [r[2] for r in results if r[2] is not None]
                print(changed,delay,window,"false",sum(r[0] for r in results),
                      "detected",30-sum(r[1] for r in results) if changed else "NA",
                      "delay",round(mean(delays),2) if delays else "NA",flush=True)
if __name__ == "__main__":
    main()
