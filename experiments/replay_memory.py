"""Measure Python allocation for full replay versus selected metadata retrieval."""
from datetime import datetime,timezone
import gc
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import tracemalloc
from queuelens import EventLog,PredictionEvent

def measure(operation):
    gc.collect()
    tracemalloc.start()
    start=perf_counter()
    rows=operation()
    elapsed=perf_counter()-start
    _,peak=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return rows,dict(python_peak_bytes=peak,seconds=elapsed,returned_rows=len(rows))

def main():
    now=datetime(2026,1,1,tzinfo=timezone.utc)
    with TemporaryDirectory() as folder:
        with EventLog(folder+"/db") as store:
            store.record_predictions([PredictionEvent("v",str(i),now,.1,{"context":"x"*4096})
                                      for i in range(1000)])
            full,baseline=measure(lambda:store.replay("v",now))
            selected,optimized=measure(lambda:store.replay("v",now,[str(i) for i in range(20)],include_features=False))
            lookup={r["event_id"]:r for r in full}
            assert all(r["probability"]==lookup[r["event_id"]]["probability"] for r in selected)
    report=dict(population=1000,context_bytes_per_prediction=4096,
                full_population_with_features=baseline,
                selected_twenty_without_features=optimized,
                scope="One development microbenchmark; tracemalloc tracks Python allocations, not total process RSS.")
    Path(__file__).with_name("replay_memory.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
