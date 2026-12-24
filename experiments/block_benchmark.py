"""Synthetic fixed-horizon benchmark. Run with PYTHONPATH=src."""
import csv
from pathlib import Path
from random import Random
from statistics import mean
from queuelens import Candidate, allocate_audits
from queuelens.decision import decide
from queuelens.rolling import decide_window

def run(seed, changed, slow, method, budget=100, changed_error=.7, window_size=5):
    generator = Random(seed)
    blocks = []
    for block in range(20):
        error_rate = changed_error if changed and block >= 10 else .1
        rows = []
        for i in range(200):
            prediction = generator.randrange(2)
            label = prediction ^ int(generator.random() < error_rate)
            rows.append(dict(event_id=f"{block}:{i}", model_version="v",
                             probability=.9 if prediction else .1, label=label))
        audits = allocate_audits([Candidate(r["event_id"], int(r["probability"] >= .5))
                                 for r in rows], budget, block_id=str(block), seed=seed*100+block)
        arrivals = {}
        for audit in audits:
            row = rows[int(audit.event_id.split(":")[-1])]
            correct = (row["probability"] >= .5) == row["label"]
            delayed = block >= 10 and (
                (slow == "correct_only" and correct) or
                (slow is True and row["probability"] >= .5))
            arrivals[audit.event_id] = block + (4 if delayed else 1)
        blocks.append((rows, audits, arrivals))
    if method == "adwin":
        from river.drift import ADWIN
        detector = ADWIN(clock=1)
        seen = set()
    false_blocks = set()
    first = None
    abstained = total = 0
    # Fixed horizon with one terminal drain tick for the final fast block.
    for tick in range(1, 21):
        if method == "adwin":
            due = []
            for index in range(tick):
                rows, audits, arrivals = blocks[index]
                for audit in audits:
                    identity = (index, audit.event_id)
                    if identity not in seen and arrivals[audit.event_id] <= tick:
                        due.append((arrivals[audit.event_id],index,audit.event_id))
            for arrival,index,event_id in sorted(due):
                row = blocks[index][0][int(event_id.split(":")[-1])]
                detector.update(int((row["probability"] >= .5) != row["label"]))
                seen.add((index,event_id))
                if detector.drift_detected:
                    if not changed or tick <= 10:
                        false_blocks.add(tick)
                    elif first is None:
                        first = tick
            total += 1
            continue
        if method in ("rolling", "rolling_kl"):
            window = []
            for index in range(max(0, tick-window_size), tick):
                data, selected, due = blocks[index]
                visible = [dict(r, label=r["label"] if due.get(r["event_id"],99) <= tick else None)
                           for r in data]
                window.append((visible, selected))
            decision = decide_window(window, alpha=.05/20, bound="kl" if method == "rolling_kl" else "hoeffding")
            total += 1
            abstained += decision.status == "insufficient_evidence"
            if decision.status == "alert":
                if not changed or tick <= 10:
                    false_blocks.add(tick)
                elif first is None:
                    first = tick
            continue
        for block in range(tick):
            rows, audits, arrivals = blocks[block]
            visible = [dict(r, label=r["label"] if arrivals.get(r["event_id"], 99) <= tick
                            else None) for r in rows]
            if method == "bounded":
                status = decide(visible, audits, threshold=.3, alpha=.05/20).status
            else:
                returned = [visible[int(a.event_id.split(":")[-1])] for a in audits
                            if visible[int(a.event_id.split(":")[-1])]["label"] is not None]
                status = "insufficient_evidence"
                if returned:
                    error = mean((r["probability"] >= .5) != r["label"] for r in returned)
                    status = "alert" if error > .3 else "within_limit"
            total += 1
            abstained += status == "insufficient_evidence"
            if status == "alert":
                if not changed or block < 10:
                    false_blocks.add(block)
                elif first is None:
                    first = tick
    return len(false_blocks), int(changed and first is None), (
        first-10 if first is not None else None), abstained/total

def main():
    destination = Path(__file__).parent / "block_results.csv"
    with destination.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["seed","true_change","slow_reviews","method","false_alert_blocks",
                         "missed_incident","delay_blocks","abstention_fraction"])
        for changed in (False, True):
            for slow in (False, True):
                for method in ("returned_error", "bounded"):
                    results = [run(seed, changed, slow, method) for seed in range(30)]
                    for seed, result in enumerate(results):
                        writer.writerow([seed, changed, slow, method, *result])
                    delays = [r[2] for r in results if r[2] is not None]
                    print(changed, slow, method,
                          "false blocks", sum(r[0] for r in results),
                          "misses", sum(r[1] for r in results),
                          "mean detected delay", round(mean(delays),2) if delays else None)
    print(destination)

if __name__ == "__main__":
    main()
