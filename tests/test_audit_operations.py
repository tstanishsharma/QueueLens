from datetime import datetime, timezone, timedelta
from tempfile import TemporaryDirectory
import unittest
from queuelens import PredictionEvent,LabelEvent
from queuelens.queue import ReviewQueue
from queuelens.schedule import MonitorStore
from queuelens.eventlog import EventConflict

class OperationRegressions(unittest.TestCase):
    def test_legacy_ingestion_times_are_not_invented_during_migration(self):
        import sqlite3
        with TemporaryDirectory() as folder:
            path=folder+'/old'
            db=sqlite3.connect(path)
            db.executescript("""CREATE TABLE predictions(model_version TEXT,event_id TEXT,event_time TEXT,probability REAL,features_json TEXT,PRIMARY KEY(model_version,event_id));
            CREATE TABLE labels(model_version TEXT,event_id TEXT,revision INTEGER,arrival_time TEXT,label INTEGER,PRIMARY KEY(model_version,event_id,revision));""")
            old='2026-01-01T00:00:00.000000+00:00'
            db.execute('INSERT INTO predictions VALUES (?,?,?,?,?)',('v','x',old,.1,'{}'))
            db.execute('INSERT INTO labels VALUES (?,?,?,?,?)',('v','x',1,old,1));db.commit();db.close()
            before=datetime(2030,1,1,tzinfo=timezone.utc)
            migration=before+timedelta(seconds=1)
            with ReviewQueue(path,clock=lambda:migration) as s:
                self.assertEqual(s.replay('v',before)[0]['label'],1)
                self.assertEqual(s.replay('v',before,knowledge_as_of=before),[])
                first=s._db.execute('SELECT recorded_at FROM predictions').fetchone()[0]
            with ReviewQueue(path,clock=lambda:migration+timedelta(seconds=1)) as s:
                self.assertEqual(s._db.execute('SELECT recorded_at FROM predictions').fetchone()[0],first)

    def test_chunked_replay_uses_one_snapshot_during_concurrent_label_import(self):
        with TemporaryDirectory() as folder:
            path=folder+'/db';now=datetime.now(timezone.utc)
            with ReviewQueue(path) as s:
                s.record_predictions([PredictionEvent('v',str(i),now,.1,{}) for i in range(750)])
                queries=[];errors=[]
                def trace(sql):
                    if sql.startswith('SELECT p.model_version'):
                        queries.append(sql)
                        if len(queries)==2:
                            try:
                                with ReviewQueue(path) as other:other.record_label(LabelEvent('v','749',now,1))
                            except Exception as error:errors.append(error)
                s._db.set_trace_callback(trace)
                rows=s.replay('v',now,[str(i) for i in range(750)])
                s._db.set_trace_callback(None)
                self.assertFalse(errors,errors)
                self.assertEqual(len(queries),2)
                self.assertIsNone(next(r for r in rows if r['event_id']=='749')['label'])
                self.assertEqual(s.replay('v',now,['749'])[0]['label'],1)

    def test_direct_storage_and_sampling_reject_ambiguous_schema_types(self):
        from queuelens import Candidate,allocate_audits
        from queuelens.adaptive import allocate_adaptive
        now=datetime.now(timezone.utc)
        with TemporaryDirectory() as folder,ReviewQueue(folder+'/db') as s:
            for event in [PredictionEvent('v','x',now,.1,[]),PredictionEvent(7,'x',now,.1,{})]:
                with self.assertRaises(ValueError):s.record_prediction(event)
        with self.assertRaises(ValueError):allocate_audits([Candidate('x',0.0)],1,block_id='b',policy='balanced_prediction')
        with self.assertRaises(ValueError):allocate_adaptive([Candidate('x',0)],1,block_id='b',seed=1.5)

    def test_release_excludes_extensionless_sqlite_and_secret_variants(self):
        import importlib.util,sqlite3
        from pathlib import Path
        spec=importlib.util.spec_from_file_location('packager',Path(__file__).resolve().parents[1]/'scripts/package_release.py')
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        with TemporaryDirectory() as folder:
            root=Path(folder);db=sqlite3.connect(root/'custom-data')
            db.execute('CREATE TABLE private (x)');db.commit();db.close()
            (root/'.env.local').write_text('sensitive setting')
            (root/'readme.txt').write_text('source')
            for n in ['custom-data','.env.local']:
                self.assertFalse(mod.releasable(root/n,root))
            self.assertTrue(mod.releasable(root/'readme.txt',root))

    def test_release_excludes_symbolic_links(self):
        import importlib.util
        from pathlib import Path
        spec=importlib.util.spec_from_file_location('packager',Path(__file__).resolve().parents[1]/'scripts/package_release.py')
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        with TemporaryDirectory() as folder:
            root=Path(folder)
            (root/'readme.txt').write_text('source')
            try:
                (root/'linked.txt').symlink_to(root/'readme.txt')
            except OSError as error:
                if getattr(error,'winerror',None)==1314:
                    self.skipTest('Windows account lacks symbolic-link creation privilege (WinError 1314)')
                raise
            self.assertFalse(mod.releasable(root/'linked.txt',root))

    def test_large_body_rejected_before_parsing_including_chunked_input(self):
        from fastapi.testclient import TestClient
        from queuelens.api import create_app
        with TemporaryDirectory() as folder,TestClient(create_app(folder+'/db',api_token='')) as c:
            response=c.post('/v1/predictions',content=(b'x'*1_000_000 for _ in range(7)),headers={'Content-Type':'application/json'})
            self.assertEqual(response.status_code,413)
            self.assertEqual(c.get('/health').status_code,200)

    def test_external_same_outcome_racing_completion_is_idempotent(self):
        with TemporaryDirectory() as folder,ReviewQueue(folder+'/db') as s:
            now=datetime.now(timezone.utc)
            s.record_prediction(PredictionEvent('v','x',now,.1,{}));s.create_block('v','b',['x'],now,1)
            s.enqueue('v','b',now+timedelta(hours=1));j=s.claim('reviewer')
            s.record_label(LabelEvent('v','x',now,1))
            self.assertEqual(s.complete('v','x',j['token'],1),dict(created=False,state='done'))
            with self.assertRaises(EventConflict):s.complete('v','x',j['token'],0)
    def test_failed_job_reconciles_later_external_outcome(self):
        with TemporaryDirectory() as folder,ReviewQueue(folder+'/db') as s:
            now=datetime.now(timezone.utc)
            s.record_prediction(PredictionEvent('v','x',now,.1,{}));s.create_block('v','b',['x'],now,1)
            s.enqueue('v','b',now+timedelta(hours=1),max_attempts=1);j=s.claim('r')
            s.fail('v','x',j['token'],'timeout');s.record_label(LabelEvent('v','x',now,1))
            self.assertEqual(s.status()['counts']['done'],1)
    def test_plan_rejects_check_before_requested_batch(self):
        with TemporaryDirectory() as folder,MonitorStore(folder+'/db') as s:
            now=datetime.now(timezone.utc);later=now+timedelta(hours=2)
            s.record_prediction(PredictionEvent('v','x',now,.1,{}));s.create_block('v','b',['x'],later,1)
            with self.assertRaises(ValueError):s.register_plan('p','v',[dict(as_of=(now+timedelta(hours=1)).isoformat(),block_ids=['b'])])
    def test_plan_rejects_overlapping_populations_at_registration(self):
        with TemporaryDirectory() as folder,MonitorStore(folder+'/db') as s:
            now=datetime.now(timezone.utc)
            s.record_prediction(PredictionEvent('v','x',now,.1,{}))
            for b in ['a','b']:s.create_block('v',b,['x'],now,1)
            with self.assertRaises(ValueError):s.register_plan('p','v',[dict(as_of=(now+timedelta(hours=1)).isoformat(),block_ids=['a','b'])])
if __name__=='__main__':unittest.main()
