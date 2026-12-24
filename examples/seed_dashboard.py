"""Populate a deterministic local dashboard demonstration. Safe to rerun."""
import os
from datetime import datetime, timezone, timedelta
from queuelens import PredictionEvent, LabelEvent
from queuelens.store import AuditStore

start=datetime(2026,1,1,tzinfo=timezone.utc)
with AuditStore(os.environ.get("QUEUELENS_DB", "queuelens.sqlite3")) as store:
    for i in range(200):
        store.record_prediction(PredictionEvent("demo-v1",str(i),start,.1,{}))
    draw=store.create_block("demo-v1","demo-block",[str(i) for i in range(200)],start,100)
    for audit in draw:
        store.record_label(LabelEvent("demo-v1",audit.event_id,start+timedelta(hours=1),1))
print("Demo saved. Replay at 2026-01-01 00:00 UTC or 01:00 UTC.")
