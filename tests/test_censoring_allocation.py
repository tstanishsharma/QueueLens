from copy import deepcopy
import unittest
from queuelens.censoring import fit,constant
from queuelens.config import ProtocolConfig
from queuelens.allocation import allocate

class AcquisitionTests(unittest.TestCase):
    def test_pending_exposure_changes_forecast_and_tail_is_not_forced_zero(self):
        returned=[dict(stratum='all',duration=.5,completed=True,error=0)]
        pending=[dict(stratum='all',duration=4,completed=False,error=None) for _ in range(20)]
        a=fit(returned,step=1,bins=4);b=fit(returned+pending,step=1,bins=4)
        self.assertGreater(a['groups']['all']['cdf'][0],b['groups']['all']['cdf'][0])
        self.assertGreater(b['groups']['all']['tail_mass'],0)
        self.assertEqual(b['groups']['all']['records'],21)
    def test_censor_before_end_is_not_a_full_bin_survivor(self):
        out=fit([dict(stratum='all',duration=.2,completed=False)],step=1,bins=2)
        self.assertEqual(out['groups']['all']['exposure'],[0,0])
    def test_all_candidate_marginals_positive_exact_budget_and_reproducible(self):
        rows=[dict(event_id=str(i),probability=.1 if i<15 else .9) for i in range(20)]
        cfg=ProtocolConfig(review_budget=6,forecast_bins=2,allocation_replicates=2).model_dump(mode='json')
        forecast=constant(step=1,bins=2)
        kwargs=dict(version_index=1,cohort_index=1,seed=32)
        out=allocate(rows,6,cfg,forecast,**kwargs)
        self.assertEqual(out,allocate(list(reversed(rows)),6,cfg,forecast,**kwargs))
        self.assertEqual(len(out['candidates']),20);self.assertEqual(sum(x['selected'] for x in out['candidates']),6)
        self.assertTrue(all(x['probability']>0 for x in out['candidates']))
    def test_flat_objective_does_not_starve_a_stratum_by_arbitrary_tie(self):
        rows=[dict(event_id=str(i),probability=.1 if i<10 else .9) for i in range(20)]
        cfg=ProtocolConfig(review_budget=6,forecast_bins=1,allocation_replicates=1).model_dump(mode='json')
        out=allocate(rows,6,cfg,constant(step=1,bins=1),version_index=1,cohort_index=1,seed=4)
        self.assertEqual(out['quota'],{'predicted_class=0':3,'predicted_class=1':3})

    def test_budget_one_merges_not_drops_rare_group(self):
        rows=[dict(event_id=str(i),probability=.1 if i<19 else .9) for i in range(20)]
        cfg=ProtocolConfig(forecast_bins=1,allocation_replicates=1).model_dump(mode='json')
        out=allocate(rows,1,cfg,constant(step=1,bins=1),version_index=1,cohort_index=1,seed=2)
        self.assertTrue(all(c['probability']==.05 for c in out['candidates']))
        self.assertEqual(list(out['groups']),['all'])
    def test_no_budget_is_explicit_no_draw_not_zero_weight_estimate(self):
        cfg=ProtocolConfig().model_dump(mode='json')
        out=allocate([dict(event_id='x',probability=.1)],0,cfg,constant(step=5,bins=4),version_index=1,cohort_index=1,seed=2)
        self.assertIsNone(out['candidates'][0]['probability'])
        self.assertFalse(out['candidates'][0]['selected'])

if __name__=='__main__':unittest.main()
