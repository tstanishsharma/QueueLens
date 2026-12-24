from datetime import datetime,timezone,timedelta
from tempfile import TemporaryDirectory
import unittest
from fastapi.testclient import TestClient
from queuelens.api import create_app
from queuelens.simulator import Scenario,simulate

class ResearchApiTests(unittest.TestCase):
    def test_routes_protect_configs_and_prevent_early_looks(self):
        with TemporaryDirectory() as d,TestClient(create_app(d+'/db',api_token='secret')) as c:
            self.assertEqual(c.post('/v1/research/protocols',json={'protocol_id':'p'}).status_code,401)
            c.headers['Authorization']='Bearer secret'
            cfg=dict(review_budget=1,look_seconds=60,decision_allocation_enabled=False)
            self.assertEqual(c.post('/v1/research/protocols',json={'protocol_id':'p','config':cfg}).status_code,200)
            self.assertEqual(c.post('/v1/research/protocols',json={'protocol_id':'p','config':dict(cfg,gamma=8)}).status_code,409)
            now=datetime.now(timezone.utc).isoformat()
            self.assertEqual(c.post('/v1/predictions',json=dict(model_version='v',event_id='x',event_time=now,probability=.1)).status_code,201)
            response=c.post('/v1/research/protocols/p/cohorts',json=dict(cohort_id='c',model_version='v',event_ids=['x']))
            self.assertEqual(response.status_code,200,response.text)
            self.assertEqual(c.post('/v1/research/protocols/p/cohorts/c/looks/1').status_code,422)
            self.assertEqual(c.get('/v1/research/protocols/p').json()['family_spent'],1)
    def test_simulation_oracle_is_deterministic_and_separate_from_admission(self):
        cfg=Scenario(seed=13,population=20,budget=6,cohorts=1,looks=3)
        a=simulate(cfg);b=simulate(cfg)
        self.assertEqual(a,b);self.assertTrue(a['replays']);self.assertTrue(a['all_intervals_cover'])
    def test_unreleased_truth_cannot_change_monitor_decisions(self):
        from dataclasses import replace
        cfg=Scenario(seed=41,population=20,budget=6,cohorts=1,looks=2,delay='never',known_rates=False,initial_error=0)
        a=simulate(cfg);b=simulate(replace(cfg,initial_error=1))
        visible=lambda r:[(x['lower'],x['upper'],x['pending'],x['status']) for x in r['decisions']]
        self.assertEqual(visible(a),visible(b))
        self.assertNotEqual(a['decisions'][0]['true_error'],b['decisions'][0]['true_error'])

    def test_false_completion_model_can_produce_a_wrong_confident_verdict(self):
        # This is an explicit limitation counterexample, not a valid-assumption case.
        out=simulate(Scenario(name='false_model',seed=991,population=600,budget=600,cohorts=1,looks=1,
            initial_error=.8,delay='misspecified',correct_rate=.22314355131420976,error_rate=10))
        self.assertTrue(out['assumptions_intentionally_violated'])
        self.assertTrue(out['any_wrong_decision'])
        self.assertFalse(out['all_intervals_cover'])

    def test_correlated_delays_use_explicit_arbitrary_delay_fallback(self):
        out=simulate(Scenario(population=20,budget=10,cohorts=1,looks=3,delay='shared_outage',response_contract='arbitrary',known_rates=False))
        self.assertTrue(out['all_intervals_cover'])
        self.assertTrue(all(d['mode']=='baseline_completion_envelope' for d in out['decisions']))

if __name__=='__main__':unittest.main()
