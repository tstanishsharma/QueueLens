"""Regression checks for atomic imports and concurrent retries."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from tempfile import TemporaryDirectory
import unittest
from fastapi.testclient import TestClient
from queuelens.api import create_app
from queuelens import EventLog, PredictionEvent

class ImportChecks(unittest.TestCase):
    def setUp(self):
        self.folder=TemporaryDirectory()
        self.database=self.folder.name+"/db"
        self.client=TestClient(create_app(self.database,api_token=""))
        self.timestamp="2026-01-01T00:00:00Z"

    def tearDown(self):
        self.client.close()
        self.folder.cleanup()

    def prediction(self,event_id,probability=.1):
        return dict(model_version="v",event_id=event_id,event_time=self.timestamp,
                    probability=probability)

    def test_prediction_batch_rolls_back_conflict(self):
        self.client.post("/v1/predictions",json=self.prediction("a"))
        batch=[self.prediction("b"),self.prediction("a",.9)]
        response=self.client.post("/v1/predictions/batch",json={"predictions":batch})
        self.assertEqual(response.status_code,409)
        response=self.client.post("/v1/predictions",json=self.prediction("b"))
        self.assertEqual(response.status_code,201)

    def test_label_csv_rolls_back_unknown_id(self):
        self.client.post("/v1/predictions",json=self.prediction("a"))
        header="model_version,event_id,arrival_time,label\n"
        row=f"v,a,{self.timestamp},1\n"
        response=self.client.post("/v1/labels/csv",content=header+row+f"v,missing,{self.timestamp},0\n",
                                  headers={"Content-Type":"text/csv"})
        self.assertEqual(response.status_code,404)
        response=self.client.post("/v1/labels/csv",content=header+row,
                                  headers={"Content-Type":"text/csv"})
        self.assertEqual(response.json()["created"],1)

    def test_csv_invalid_probability_leaves_no_partial_insert(self):
        content="model_version,event_id,event_time,probability\n"+f"v,a,{self.timestamp},.1\nv,b,{self.timestamp},2\n"
        response=self.client.post("/v1/predictions/csv",content=content,
                                  headers={"Content-Type":"text/csv"})
        self.assertEqual(response.status_code,422)
        self.assertEqual(self.client.post("/v1/predictions",json=self.prediction("a")).status_code,201)

    def test_invalid_label_type_and_time_are_rejected(self):
        self.client.post("/v1/predictions",json=self.prediction("a"))
        label=dict(model_version="v",event_id="a",arrival_time=self.timestamp,label=1.)
        self.assertEqual(self.client.post("/v1/labels",json=label).status_code,422)
        label.update(label=1,arrival_time="2025-01-01T00:00:00Z")
        self.assertEqual(self.client.post("/v1/labels",json=label).status_code,422)

    def test_concurrent_retries_insert_once(self):
        with EventLog(self.database):
            pass
        timestamp=datetime(2026,1,1,tzinfo=timezone.utc)
        def write(_):
            with EventLog(self.database) as store:
                return store.record_prediction(PredictionEvent("v","a",timestamp,.1,{}))
        with ThreadPoolExecutor(max_workers=4) as pool:
            outcomes=list(pool.map(write,range(12)))
        self.assertEqual(sum(outcomes),1)

if __name__=="__main__":
    unittest.main()
