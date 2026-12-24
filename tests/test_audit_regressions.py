"""Adversarial regressions discovered by auditing the 0.2.0 source ZIP."""
from datetime import datetime, timezone, timedelta
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sqlite3
import unittest
from queuelens import PredictionEvent, LabelEvent, Candidate, allocate_audits, AuditSelection
from queuelens.store import AuditStore
from queuelens.schedule import MonitorStore
from queuelens.risk import estimate_risk
from queuelens.rolling import decide_window
from queuelens.diagnostics import diagnose

T=datetime(2026,1,1,tzinfo=timezone.utc)

class AuditRegressions(unittest.TestCase):
    def setUp(self):
        self.folder=TemporaryDirectory();self.path=self.folder.name+'/db'
    def tearDown(self):self.folder.cleanup()
    def seed(self,s,n=4):
        s.record_predictions([PredictionEvent('v',str(i),T,.1 if i%2==0 else .9,{}) for i in range(n)])
    def test_stratified_tiny_budget_cannot_persist_zero_support(self):
        with AuditStore(self.path) as s:
            self.seed(s)
            with self.assertRaises(ValueError):s.create_block('v','b',['0','1'],T,1,'balanced_prediction')
            self.assertEqual(s._db.execute('SELECT COUNT(*) FROM audit_blocks').fetchone()[0],0)
    def test_zero_and_fractional_budgets_rejected_before_persistence(self):
        with AuditStore(self.path) as s:
            self.seed(s)
            for b in (0,1.5,True):
                with self.subTest(b=b),self.assertRaises(ValueError):s.create_block('v','b',['0','1'],T,b)
    def test_already_ingested_future_label_cannot_be_used_to_choose_a_draw(self):
        with AuditStore(self.path) as s:
            self.seed(s);s.record_label(LabelEvent('v','0',T+timedelta(days=1),1))
            with self.assertRaises(ValueError):s.create_block('v','b',['0','1'],T,1)
    def test_adaptive_current_future_label_cannot_leak(self):
        with AuditStore(self.path) as s:
            self.seed(s);s.record_label(LabelEvent('v','0',T+timedelta(days=1),1))
            with self.assertRaises(ValueError):s.create_adaptive_block('v','b',['0','1','2','3'],T,4)
    def test_contradictory_revision_time_order_rejected(self):
        with AuditStore(self.path) as s:
            self.seed(s);s.record_label(LabelEvent('v','0',T+timedelta(hours=2),0))
            with self.assertRaises(ValueError):s.record_label(LabelEvent('v','0',T+timedelta(hours=1),1,2))
    def test_consistent_out_of_order_revision_ingestion_allowed(self):
        with AuditStore(self.path) as s:
            self.seed(s);s.record_label(LabelEvent('v','0',T+timedelta(hours=2),1,2))
            s.record_label(LabelEvent('v','0',T+timedelta(hours=1),0,1))
            self.assertEqual(s.replay('v',T+timedelta(hours=1))[0]['label'],0)
    def test_sampling_validation_has_no_bool_or_float_integer_coercion(self):
        for b in (True,1.5):
            with self.subTest(b=b),self.assertRaises(ValueError):allocate_audits([Candidate('a',0)],b,block_id='b')
    def test_risk_rejects_nonbinary_label_and_nonfinite_probability(self):
        draw=[AuditSelection('a','all',1,'b','uniform',0)]
        for probability,label in ((float('nan'),0),(.1,2),(.1,True)):
            with self.subTest(probability=probability,label=label),self.assertRaises(ValueError):
                estimate_risk([dict(model_version='v',event_id='a',probability=probability,label=label)],draw)
    def test_revised_label_cannot_silently_change_confidence_target(self):
        with AuditStore(self.path) as s:
            self.seed(s);s.create_block('v','b',['0'],T,1)
            s.record_label(LabelEvent('v','0',T,0));s.record_label(LabelEvent('v','0',T+timedelta(hours=1),1,2))
            with self.assertRaises(ValueError):estimate_risk(*s.replay_block('v','b',T+timedelta(hours=1)))
    def test_population_overlap_rejected_by_math_layer(self):
        rows=[dict(model_version='v',event_id=str(i),probability=.1,label=0) for i in range(4)]
        blocks=[(rows,allocate_audits([Candidate(r['event_id'],0) for r in rows],4,block_id=b,seed=i)) for i,b in enumerate(('a','b'))]
        with self.assertRaises(ValueError):decide_window(blocks)
    def test_diagnostics_checks_population_overlap_not_just_selected_ids(self):
        rows=[dict(model_version='v',event_id=str(i),probability=.1,label=None) for i in range(4)]
        blocks=[(rows,[AuditSelection(str(i),'all',.25,b,'uniform',i)]) for i,b in enumerate(('a','b'))]
        with self.assertRaises(ValueError):diagnose(blocks)
    def test_plan_cannot_refer_to_unfrozen_future_population(self):
        with MonitorStore(self.path) as s:
            with self.assertRaises(ValueError):s.register_plan('p','v',[dict(as_of=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),block_ids=['missing'])])
    def test_ingestion_cutoff_survives_reopen_and_backdated_import(self):
        # A wall clock can repeat a timestamp, especially on Windows. Explicit
        # phases test strict before/after ordering without relying on its ticks.
        cutoff=T+timedelta(days=1)
        clock=[cutoff+timedelta(seconds=1)]
        with AuditStore(self.path,clock=lambda:clock[0]) as s:
            self.seed(s);s.create_block('v','b',['0'],T,1)
            before=clock[0]
            clock[0]=before+timedelta(seconds=1)
            s.record_label(LabelEvent('v','0',T,1))
        clock[0]+=timedelta(seconds=1)
        with AuditStore(self.path,clock=lambda:clock[0]) as s:
            rows,_=s.replay_block('v','b',T,knowledge_as_of=before)
            self.assertIsNone(rows[0]['label'])
            self.assertEqual(s.replay('v',T)[0]['label'],1) # explicit retrospective event-time view
            self.assertEqual(s.replay('v',T,knowledge_as_of=cutoff),[])
            # The trusted cutoff is inclusive at the persisted label timestamp.
            self.assertIsNone(s.replay('v',T,knowledge_as_of=before+timedelta(microseconds=999999))[0]['label'])
            self.assertEqual(s.replay('v',T,knowledge_as_of=before+timedelta(seconds=1))[0]['label'],1)
    def test_event_rows_are_append_only_through_sql(self):
        with AuditStore(self.path) as s:
            self.seed(s)
            with self.assertRaises(sqlite3.IntegrityError):s._db.execute("UPDATE predictions SET probability=.9 WHERE event_id='0'")
    def test_due_plan_excludes_labels_imported_after_check_time(self):
        now=datetime.now(timezone.utc)
        with MonitorStore(self.path) as s:
            self.seed(s);s.create_block('v','b',['0'],T,1)
            due=now+timedelta(hours=1)
            s.register_plan('p','v',[dict(as_of=due.isoformat(),block_ids=['b'])])
            class Later(datetime):
                @classmethod
                def now(cls,tz=None):return due+timedelta(seconds=1)
            with patch('queuelens.eventlog.datetime',Later),patch('queuelens.schedule.datetime',Later):
                s.record_label(LabelEvent('v','0',T,1))
                result=s.run_check('p',0)
            self.assertEqual(result['decision']['status'],'insufficient_evidence')
            self.assertEqual(result['decision']['lower'],0)
    def test_threshold_tolerance_cannot_certify_a_false_within_limit(self):
        from queuelens.decision import decide
        rows=[dict(model_version='v',event_id=str(i),probability=.1,label=int(i==0)) for i in range(3)]
        draw=allocate_audits([Candidate(str(i),0) for i in range(3)],3,block_id='b')
        self.assertEqual(decide(rows,draw,threshold=1/3-5e-13).status,'alert')

    def test_rolling_safe_default_does_not_assume_fixed_independent_populations(self):
        blocks=[]
        for b in range(2):
            rows=[dict(model_version='v',event_id=f'{b}-{i}',probability=.1,label=0) for i in range(100)]
            draw=allocate_audits([Candidate(r['event_id'],0) for r in rows],50,block_id=str(b),seed=b)
            blocks.append((rows,draw))
        safe=decide_window(blocks)
        extra_assumption=decide_window(blocks,assume_fixed_independent=True)
        self.assertGreater(safe.upper,extra_assumption.upper)
        # A completed census target remains exact in either mode.
        census=[(rows,allocate_audits([Candidate(r['event_id'],0) for r in rows],100,block_id=str(i),seed=i)) for i,(rows,_) in enumerate(blocks)]
        self.assertEqual(decide_window(census).upper,0)

    def test_cached_check_still_validates_index_type(self):
        with MonitorStore(self.path) as s:
            with self.assertRaises(ValueError):s.run_check('p',True)

if __name__=='__main__':unittest.main()
