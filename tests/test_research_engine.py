from datetime import datetime,timezone,timedelta
from tempfile import TemporaryDirectory
from itertools import product
import sqlite3
import unittest
from queuelens.engine import ResearchEngine
from queuelens.eventlog import PredictionEvent,LabelEvent,EventConflict
from queuelens.queue import QueueFull
from queuelens.ledger import verify

T=datetime(2030,1,1,tzinfo=timezone.utc)
class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.path=self.tmp.name+'/db';self.now=T
        self.e=ResearchEngine(self.path,clock=lambda:self.now)
    def tearDown(self):self.e.close();self.tmp.cleanup()
    def seed(self,version='v',n=8):
        for i in range(n):self.e.record_prediction(PredictionEvent(version,str(i),self.now,.9 if i%2 else .1,{}))
    def register(self,**config):
        cfg=dict(review_budget=4,look_seconds=1,forecast_bins=1,allocation_replicates=1);cfg.update(config)
        self.e.register('p',cfg)
    def admit(self):return self.e.admit('p','c','v',[str(i) for i in range(8)])
    def test_late_import_never_changes_earlier_fixed_grid_or_cached_decision(self):
        self.register();self.seed();c=self.admit()
        self.now=T+timedelta(seconds=2)
        i=next(x['event_id'] for x in c['allocation']['candidates'] if x['selected'])
        self.e.record_label(LabelEvent('v',i,T+timedelta(seconds=1),1))
        first=self.e.issue('p','c',1)
        self.assertEqual(first['result']['pending'],4)
        self.assertEqual(self.e.issue('p','c',2)['result']['pending'],3)
        self.assertEqual(first,self.e.issue('p','c',1))
        self.assertTrue(self.e.replay_decision(first['sequence'])['reproduced'])
    def test_future_declared_arrival_does_not_leak_through_ingestion(self):
        self.register();self.seed();c=self.admit()
        i=next(x['event_id'] for x in c['allocation']['candidates'] if x['selected'])
        self.now=T+timedelta(seconds=.5)
        self.e.record_label(LabelEvent('v',i,T+timedelta(seconds=10),1))
        self.now=T+timedelta(seconds=1)
        self.assertEqual(self.e.issue('p','c',1)['result']['pending'],4)
    def test_admission_budget_and_capacity_are_atomic_and_retries_are_free(self):
        self.register(family_budget=4);self.seed();c=self.admit()
        self.assertEqual(c,self.admit());self.assertEqual(self.e.status_protocol('p')['family_spent'],4)
        self.seed('new')
        count=self.e._db.execute('SELECT COUNT(*) FROM ql_ledger').fetchone()[0]
        with self.assertRaises(QueueFull):self.e.admit('p','d','new',[str(i) for i in range(8)])
        self.assertEqual(self.e._db.execute('SELECT COUNT(*) FROM ql_ledger').fetchone()[0],count)
        self.assertEqual(self.e._db.execute('SELECT COUNT(*) FROM ql_cohorts').fetchone()[0],1)
    def test_family_allowance_cannot_reset_and_versions_are_immutable(self):
        self.register()
        with self.assertRaises(EventConflict):self.e.register('p',dict(review_budget=3))
        with self.assertRaises(EventConflict):self.e.register('other',dict(alpha=.1))
        out=self.e.register('other',dict())
        self.assertEqual(out['version_index'],2)
    def test_research_population_cannot_be_reused_after_new_protocol(self):
        self.register();self.seed();self.admit();self.e.register('other',{})
        with self.assertRaises(EventConflict):self.e.admit('other','d','v',['0','1'])
    def test_revision_suspends_current_use_and_future_issuance(self):
        self.register();self.seed();c=self.admit();self.now=T+timedelta(seconds=1)
        i=next(x['event_id'] for x in c['allocation']['candidates'] if x['selected'])
        self.e.record_label(LabelEvent('v',i,self.now,0));first=self.e.issue('p','c',1)
        self.now+=timedelta(seconds=.1);self.e.record_label(LabelEvent('v',i,self.now,1,2))
        self.assertTrue(self.e.status_protocol('p')['cohorts'][0]['current_use_suspended'])
        self.now=T+timedelta(seconds=2)
        self.assertEqual(self.e.issue('p','c',2)['result']['status'],'suspended_revision')
        self.assertTrue(self.e.replay_decision(first['sequence'])['reproduced'])
    def test_known_future_correction_suspends_even_before_declared_revision_arrival(self):
        self.register();self.seed();c=self.admit();self.now=T+timedelta(seconds=.2)
        i=next(x['event_id'] for x in c['allocation']['candidates'] if x['selected'])
        self.e.record_label(LabelEvent('v',i,self.now,0))
        self.now=T+timedelta(seconds=.3)
        self.e.record_label(LabelEvent('v',i,T+timedelta(seconds=100),1,2))
        self.now=T+timedelta(seconds=1)
        self.assertEqual(self.e.issue('p','c',1)['result']['status'],'suspended_revision')

    def test_forged_payload_is_detected_even_if_sql_guards_are_removed(self):
        self.register()
        self.e._db.execute('DROP TRIGGER ql_ledger_no_update')
        self.e._db.execute("UPDATE ql_ledger SET payload='{}'");self.e._db.commit()
        with self.assertRaises(ValueError):verify(self.e._db)

    def test_clock_rollback_is_rejected_transactionally(self):
        self.seed();before=self.e._db.execute('SELECT COUNT(*) FROM predictions').fetchone()[0]
        self.now-=timedelta(seconds=1)
        with self.assertRaises(ValueError):self.e.record_prediction(PredictionEvent('v','late',self.now,.1,{}))
        self.assertEqual(self.e._db.execute('SELECT COUNT(*) FROM predictions').fetchone()[0],before)
    def test_out_of_order_labels_and_duplicate_retries_preserve_count(self):
        self.register();self.seed();c=self.admit()
        chosen=[x['event_id'] for x in c['allocation']['candidates'] if x['selected']]
        self.now=T+timedelta(seconds=3)
        for i,age in zip(chosen,[2,1,2,1]):
            label=LabelEvent('v',i,T+timedelta(seconds=age),1)
            self.assertTrue(self.e.record_label(label));self.assertFalse(self.e.record_label(label))
        self.assertEqual(self.e.issue('p','c',1)['result']['pending'],4)
        self.assertEqual(self.e.issue('p','c',3)['result']['pending'],0)
    def test_worker_skips_missed_grid_without_spending_reset(self):
        self.register();self.seed();self.admit();self.now=T+timedelta(seconds=5.8)
        out=self.e.run_due();self.assertEqual(len(out),1);self.assertEqual(out[0]['look_index'],5)
        self.assertEqual(self.e.run_due(),[])
        with self.assertRaises(ValueError):self.e.issue('p','c',4)
    def test_anytime_off_enforces_precommitted_single_look(self):
        self.register(anytime_enabled=False,single_look_index=2);self.seed();self.admit();self.now=T+timedelta(seconds=5)
        with self.assertRaises(ValueError):self.e.issue('p','c',1)
        self.assertEqual(self.e.run_due()[0]['look_index'],2)
        with self.assertRaises(ValueError):self.e.issue('p','c',3)
    def test_restart_replay_uses_recorded_config_and_inputs(self):
        self.register();self.seed();self.admit();self.now=T+timedelta(seconds=1)
        issued=self.e.issue('p','c',1);head=verify(self.e._db)
        self.e.close();self.e=ResearchEngine(self.path,clock=lambda:self.now)
        self.assertEqual(head,verify(self.e._db))
        self.assertEqual(issued,self.e.replay_decision(issued['sequence'])['decision'])
    def test_ledger_and_protocol_cannot_be_mutated(self):
        self.register()
        for sql in ["UPDATE ql_protocols SET version_index=9","DELETE FROM ql_ledger"]:
            with self.assertRaises(sqlite3.IntegrityError):self.e._db.execute(sql)
            self.e._db.rollback()
    def test_zero_budget_and_empty_membership_fail_safely(self):
        self.register(review_budget=0);self.seed();self.admit();self.now=T+timedelta(seconds=1)
        result=self.e.issue('p','c',1)['result']
        self.assertEqual((result['lower'],result['upper']),(0,1))
        with self.assertRaises(ValueError):self.e.admit('p','empty','v',[])

class SwitchTests(unittest.TestCase):
    def test_all_sixteen_switch_combinations_are_executable_and_replayable(self):
        names=['arrival_model_enabled','delay_correction_enabled','anytime_enabled','decision_allocation_enabled']
        for bits in product((False,True),repeat=4):
            with self.subTest(bits=bits),TemporaryDirectory() as d:
                now=[T]
                with ResearchEngine(d+'/db',clock=lambda:now[0]) as e:
                    cfg=dict(zip(names,bits));cfg.update(review_budget=2,look_seconds=1,forecast_bins=1,allocation_replicates=1,response_contract='conditionally_independent')
                    e.register('p',cfg)
                    for i in range(4):e.record_prediction(PredictionEvent('v',str(i),T,.1 if i%2 else .9,{}))
                    c=e.admit('p','c','v',[str(i) for i in range(4)])
                    self.assertEqual(c['forecast']['model']=='constant-advisory-v1',not bits[0])
                    now[0]+=timedelta(seconds=1);out=e.issue('p','c',1)
                    self.assertEqual(out['result']['mode']=='delay_sensitivity',bits[1])
                    self.assertTrue(e.replay_decision(out['sequence'])['reproduced'])
                    if not bits[3]:self.assertEqual(c['allocation']['search'],'uniform_srs')

if __name__=='__main__':unittest.main()
