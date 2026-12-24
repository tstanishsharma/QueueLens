"""Tiny demonstration of event-time versus label-arrival-time replay."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile

from queuelens import EventLog, LabelEvent, PredictionEvent


now = datetime.now(timezone.utc).replace(microsecond=0)
with tempfile.TemporaryDirectory() as folder:
    with EventLog(Path(folder) / "demo.sqlite3") as log:
        prediction = PredictionEvent(
            model_version="demo-v1", event_id="txn-001", event_time=now,
            probability=0.82, features={"amount": 45.0, "channel": "web"},
        )
        log.record_prediction(prediction)
        print("Immediately after prediction:", log.replay("demo-v1", now))

        arrival = now + timedelta(hours=2)
        log.record_label(LabelEvent("demo-v1", "txn-001", arrival, label=1))
        print("Before label arrival:", log.replay("demo-v1", now + timedelta(hours=1)))
        print("After label arrival:", log.replay("demo-v1", arrival))
