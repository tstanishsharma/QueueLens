from datetime import datetime,timezone,timedelta
from tempfile import TemporaryDirectory
import unittest
from queuelens import EventLog,PredictionEvent,LabelEvent

class ReplayChecks(unittest.TestCase):
    def test_filtered_chunked_replay_preserves_revisions_and_omits_features(self):
        now=datetime(2026,1,1,tzinfo=timezone.utc)
        with TemporaryDirectory() as folder:
            with EventLog(folder+"/db") as store:
                store.record_predictions([PredictionEvent("v",str(i),now,.1,{"context":"x"*1024}) for i in range(750)])
                store.record_label(LabelEvent("v","1",now,0))
                store.record_label(LabelEvent("v","1",now+timedelta(hours=1),1,revision=2))
                selected=[str(i) for i in range(600)]
                rows=store.replay("v",now,selected,include_features=False)
                self.assertEqual(len(rows),600)
                self.assertTrue(all(row["features"]=={} for row in rows))
                self.assertEqual(next(r for r in rows if r["event_id"]=="1")["label"],0)
                later=store.replay("v",now+timedelta(hours=1),["1"])
                self.assertEqual(later[0]["label"],1)
                self.assertEqual(later[0]["features"]["context"],"x"*1024)
                self.assertEqual(store.replay("v",now,[]),[])

    def test_rolling_rejects_reused_non_census_seed(self):
        from queuelens import Candidate,allocate_audits
        from queuelens.rolling import decide_window
        blocks=[]
        for block in ("a","b"):
            rows=[dict(model_version="v",event_id=f"{block}-{i}",probability=.1,label=0) for i in range(10)]
            draw=allocate_audits([Candidate(row["event_id"],0) for row in rows],4,block_id=block,seed=9)
            blocks.append((rows,draw))
        with self.assertRaises(ValueError):
            decide_window(blocks)

if __name__=="__main__":unittest.main()
