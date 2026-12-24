from datetime import datetime,timezone,timedelta
from tempfile import TemporaryDirectory
import unittest
from queuelens.aggregate import AggregateStore
from queuelens import PredictionEvent,LabelEvent

class AggregationTests(unittest.TestCase):
    def test_empty_window_has_no_risk_claim_and_replays(self):
        with TemporaryDirectory() as d,AggregateStore(d+'/db') as e:
            out=e.issue_aggregate([])
            self.assertEqual(out['result']['status'],'empty_window');self.assertFalse(out['result']['target_defined'])
            self.assertTrue(e.replay_aggregate(out['sequence'])['reproduced'])
    def test_disjoint_union_weights_populations_and_blocks_duplicate_membership(self):
        now=[datetime(2030,1,1,tzinfo=timezone.utc)]
        with TemporaryDirectory() as d,AggregateStore(d+'/db',clock=lambda:now[0]) as e:
            e.register('p',dict(review_budget=4,look_seconds=1,decision_allocation_enabled=False,delay_correction_enabled=False))
            for b,n,label in [('a',1,0),('b',3,1)]:
                ids=[b+str(i) for i in range(n)]
                for i in ids:e.record_prediction(PredictionEvent('v',i,now[0],.1,{}))
                e.admit('p',b,'v',ids)
                for i in ids:e.record_label(LabelEvent('v',i,now[0],label))
            now[0]+=timedelta(seconds=1)
            for b in ['a','b']:e.issue('p',b,1)
            refs=[dict(protocol_id='p',cohort_id=b) for b in ['a','b']]
            out=e.issue_aggregate(refs)
            self.assertLessEqual(out['result']['lower'],.75);self.assertGreaterEqual(out['result']['upper'],.75)
            self.assertAlmostEqual(out['result']['lower'],out['result']['upper'])
            self.assertTrue(e.replay_aggregate(out['sequence'])['reproduced'])
            with self.assertRaises(ValueError):e.issue_aggregate(refs+refs)

if __name__=='__main__':unittest.main()
