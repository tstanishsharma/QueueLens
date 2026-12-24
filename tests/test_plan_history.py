from datetime import datetime,timezone,timedelta
from tempfile import TemporaryDirectory
import unittest
from queuelens import PredictionEvent,LabelEvent
from queuelens.schedule import MonitorStore

class PlanHistoryChecks(unittest.TestCase):
    def test_past_labels_allow_future_plan_but_target_labels_are_rejected(self):
        now=datetime.now(timezone.utc)
        check_time=(now+timedelta(days=1)).isoformat()
        with TemporaryDirectory() as directory:
            with MonitorStore(directory+"/db") as store:
                store.record_prediction(PredictionEvent("v","old",now,.1,{}))
                store.create_block("v","old-batch",["old"],now,1)
                store.record_label(LabelEvent("v","old",now,1))
                store.record_prediction(PredictionEvent("v","new",now,.1,{}))
                store.create_block("v","future-batch",["new"],now,1)
                result=store.register_plan("new-plan","v",[dict(as_of=check_time,block_ids=["future-batch"])])
                self.assertEqual(result["checks"],1)
                with self.assertRaises(ValueError):
                    store.register_plan("invalid-plan","v",[dict(as_of=check_time,block_ids=["old-batch"])])

if __name__=="__main__":unittest.main()
