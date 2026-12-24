"""Audit creation, delayed labels and decision replay across a database restart."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from queuelens import PredictionEvent, LabelEvent
from queuelens.store import AuditStore
from queuelens.decision import decide

def main():
    start = datetime(2026,1,1,tzinfo=timezone.utc)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "demo.sqlite3"
        with AuditStore(path) as store:
            for i in range(200):
                store.record_prediction(PredictionEvent("v1",str(i),start,.1,{}))
            draw = store.create_block("v1","b1",[str(i) for i in range(200)],start,100)
            before = decide(*store.replay_block("v1","b1",start), threshold=.3)
            for audit in draw:
                store.record_label(LabelEvent("v1",audit.event_id,start+timedelta(hours=1),1))
        with AuditStore(path) as reopened:
            assert reopened.create_block("v1","b1",[str(i) for i in range(200)],start,100) == draw
            assert decide(*reopened.replay_block("v1","b1",start),threshold=.3) == before
            after = decide(*reopened.replay_block("v1","b1",start+timedelta(hours=1)),threshold=.3)
            assert before.status == "insufficient_evidence" and after.status == "alert"
            print("Before label arrival:",before)
            print("After restart and label arrival:",after)
            print("Identical retry preserved all 100 audit selections.")
if __name__ == "__main__":
    main()
