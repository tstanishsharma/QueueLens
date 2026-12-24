"""Independent elementary oracles for the count certificate."""
from itertools import combinations,product
from math import log,exp
import unittest
from queuelens.config import ProtocolConfig
from queuelens.delay_certificate import feasible_counts,evaluate,_interval
from queuelens.anytime import allowances

def snapshot(n=10,k1=0,k0=2,**settings):
    cfg=ProtocolConfig(review_budget=n,look_seconds=1,**settings).model_dump(mode='json')
    return dict(config=cfg,version_index=1,cohort_index=1,groups={'all':dict(population=n,sample=n)},
                history=[dict(index=1,age_seconds=1,counts={'all':[k1,k0]})])

class CountTests(unittest.TestCase):
    def test_no_assumptions_reduces_to_all_logical_completions(self):
        for n in range(1,9):
            for k1 in range(n+1):
                for k0 in range(n-k1+1):
                    self.assertEqual(feasible_counts(n,k1,k0,log(.01)),list(range(k1,n-k0+1)))
    def test_sensitivity_sets_expand_monotonically(self):
        for n,k1,k0 in [(20,0,10),(30,8,5),(40,3,20)]:
            previous=set()
            for gamma in [1,2,4,16,None]:
                current=set(feasible_counts(n,k1,k0,log(.05),gamma))
                self.assertLessEqual(previous,current);previous=current
    def test_complete_census_is_exact_including_zero(self):
        for wrong in range(11):
            ci=evaluate(snapshot(10,wrong,10-wrong,delay_correction_enabled=False))
            self.assertLessEqual(ci['lower'],wrong/10);self.assertGreaterEqual(ci['upper'],wrong/10)
            self.assertAlmostEqual(ci['lower'],ci['upper'])
        self.assertEqual(evaluate(snapshot(10,0,10))['upper'],0)
    def test_forecast_cannot_certify_independence(self):
        s=snapshot(100,0,30,response_contract='arbitrary',completion_rates={'*':(.1,10)})
        ci=evaluate(s)
        self.assertEqual(ci['mode'],'baseline_completion_envelope');self.assertAlmostEqual(ci['upper'],.7)
        self.assertIsNone(ci['raw_model_conditional_estimate'])
    def test_known_error_fast_returns_can_tighten_a_censored_census(self):
        ci=evaluate(snapshot(600,10,25,response_contract='conditionally_independent',gamma=None,completion_rates={'*':(.05,10)}))
        self.assertLess(ci['upper'],.1)
        self.assertGreater(ci['baseline_upper'],.9)
        self.assertEqual(ci['status'],'within_limit')
        self.assertTrue(ci['estimate_identified'])
    def test_incompatible_assumption_abstains_not_empty_interval(self):
        ci=evaluate(snapshot(50,20,10,response_contract='conditionally_independent',gamma=None,completion_rates={'*':(0,0)}))
        self.assertEqual(ci['status'],'assumption_conflict')
        self.assertEqual((ci['lower'],ci['upper']),(0,1))
    def test_frontier_is_an_assumption_not_an_estimate(self):
        ci=evaluate(snapshot(1000,0,300,response_contract='conditionally_independent',gamma=1))
        self.assertEqual(ci['status'],'within_limit')
        self.assertIsNotNone(ci['frontier']);self.assertIsNone(ci['raw_model_conditional_estimate'])
    def test_exhaustive_tiny_populations_pending_masks_cover_complete_estimate(self):
        for losses in product((0,1),repeat=5):
            for selected in combinations(range(5),3):
                m=sum(losses[i] for i in selected)
                for mask in product((0,1),repeat=3):
                    k1=sum(losses[i] for i,on in zip(selected,mask) if on)
                    k0=sum(1-losses[i] for i,on in zip(selected,mask) if on)
                    self.assertIn(m,feasible_counts(3,k1,k0,log(.01)))
    def test_selection_and_response_spending_do_not_reset(self):
        total=0.
        for j in range(1,31):
            for b in range(1,31):
                a=allowances(.05,j,b,1,2)
                total+=exp(a['log_selection'])
                total+=sum(4*exp(allowances(.05,j,b,k,2)['log_response']) for k in range(1,31))
        self.assertLess(total,.05)
        self.assertLess(allowances(.05,2,1,1,2)['log_selection'],allowances(.05,1,1,1,2)['log_selection'])
    def test_invalid_counts_or_non_grid_ages_are_rejected(self):
        s=snapshot();s['history'][0]['counts']['all']=[11,0]
        with self.assertRaises(ValueError):evaluate(s)
        s=snapshot();s['history'][0]['age_seconds']=.5
        with self.assertRaises(ValueError):evaluate(s)

    def test_tiny_spending_is_handled_in_log_space_without_false_precision(self):
        s=snapshot();s['groups']['all']['population']=100;s['version_index']=10**300
        ci=evaluate(s)
        self.assertEqual((ci['lower'],ci['upper']),(0,1))
        self.assertEqual(ci['status'],'insufficient_evidence')

    def test_zero_sample_has_no_fabricated_estimate(self):
        ci=evaluate(snapshot(0,0,0))
        self.assertEqual((ci['lower'],ci['upper']),(0,1))
        self.assertEqual(ci['status'],'insufficient_evidence')

if __name__=='__main__':unittest.main()
