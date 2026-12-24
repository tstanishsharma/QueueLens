"""Descriptive comparison of risk-limit decisions and error-change signals."""
from random import Random
from pathlib import Path
import csv
from river.drift import ADWIN
from queuelens import Candidate,allocate_audits
from queuelens.rolling import decide_window

def main():
    records=[]
    for name,rates in [("stable_low",(.1,.1)),("stable_high",(.6,.6)),
                       ("improving",(.6,.1)),("deteriorating",(.1,.6))]:
        for seed in range(30):
            rng=Random(3000+seed)
            detector=ADWIN(clock=1)
            blocks=[]
            for block in range(20):
                rate=rates[int(block>=10)]
                rows=[dict(event_id=f"{block}:{i}",model_version="v",probability=.1,
                           label=int(rng.random()<rate)) for i in range(200)]
                draw=allocate_audits([Candidate(f"{block}:{i}",0) for i in range(200)],100,
                                     block_id=str(block),seed=seed*100+block)
                signals=0
                for audit in draw:
                    detector.update(rows[int(audit.event_id.split(":")[-1])]["label"])
                    signals+=detector.drift_detected
                blocks.append((rows,draw))
                window=blocks[max(0,block-4):]
                decision=decide_window(window,threshold=.3,alpha=.05/20,bound="kl")
                actual=sum(r["label"] for data,_ in window for r in data)/(len(window)*200)
                records.append([name,seed,block,actual,decision.status,signals])
        subset=[r for r in records if r[0]==name]
        print(name,"risk alerts",sum(r[4]=="alert" for r in subset),
              "change signals",sum(r[5] for r in subset),
              "incorrect risk alerts",sum(r[4]=="alert" and r[3]<=.3 for r in subset),flush=True)
    with Path(__file__).with_name("monitor_objectives.csv").open("w",newline="") as stream:
        writer=csv.writer(stream)
        writer.writerow(["scenario","seed","block","actual_window_error","risk_decision","adwin_signals"])
        writer.writerows(records)
if __name__=="__main__":
    main()
