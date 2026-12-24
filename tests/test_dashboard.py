"""The presentation API must preserve scientific state and protocol boundaries."""
from datetime import datetime,timezone,timedelta
from tempfile import TemporaryDirectory
import unittest
from fastapi.testclient import TestClient
from queuelens.engine import ResearchEngine
from queuelens import PredictionEvent,LabelEvent
from queuelens.dashboard import dashboard_snapshot
from queuelens.api import create_app

class DashboardChecks(unittest.TestCase):
    def test_empty_and_error_responses_are_authenticated(self):
        with TemporaryDirectory() as d,TestClient(create_app(d+'/db',api_token='test')) as c:
            self.assertEqual(c.get('/v1/dashboard').status_code,401)
            c.headers['Authorization']='Bearer test'
            self.assertEqual(c.get('/v1/dashboard').json()['cohorts'],[])
            self.assertEqual(c.get('/v1/dashboard?protocol_id=missing').status_code,404)
    def test_reading_the_overview_never_issues_a_decision_or_appends_an_event(self):
        now=datetime.now(timezone.utc)
        with TemporaryDirectory() as d,ResearchEngine(d+'/db') as e:
            e.register('p',dict(review_budget=1,decision_allocation_enabled=False))
            e.record_prediction(PredictionEvent('v','x',now,.1,{}));e.admit('p','c','v',['x'])
            before=e._db.execute('SELECT MAX(seq) FROM ql_ledger').fetchone()[0]
            value=dashboard_snapshot(e,'p');dashboard_snapshot(e,'p')
            self.assertEqual(e._db.execute('SELECT MAX(seq) FROM ql_ledger').fetchone()[0],before)
            self.assertEqual(e._db.execute('SELECT COUNT(*) FROM ql_looks').fetchone()[0],0)
            c=value['cohorts'][0]
            self.assertEqual(c['status'],'no_certificate');self.assertEqual(c['pending'],1)
            self.assertIsNone(c['estimate']);self.assertEqual(c['population'],1)
    def test_suspension_does_not_display_an_old_narrow_interval_as_current(self):
        clock=[datetime(2030,1,1,tzinfo=timezone.utc)]
        with TemporaryDirectory() as d,ResearchEngine(d+'/db',clock=lambda:clock[0]) as e:
            e.register('p',dict(review_budget=1,look_seconds=1));e.record_prediction(PredictionEvent('v','x',clock[0],.1,{}));e.admit('p','c','v',['x'])
            clock[0]+=timedelta(seconds=1);e.record_label(LabelEvent('v','x',clock[0],0));e.issue('p','c',1)
            clock[0]+=timedelta(seconds=1);e.record_label(LabelEvent('v','x',clock[0],1,2))
            c=dashboard_snapshot(e,'p')['cohorts'][0]
            self.assertEqual(c['status'],'suspended_revision');self.assertEqual((c['lower'],c['upper']),(0,1));self.assertIsNone(c['estimate'])
    def test_activity_filter_does_not_confuse_protocol_prefixes(self):
        clock=[datetime(2030,1,1,tzinfo=timezone.utc)]
        with TemporaryDirectory() as d,ResearchEngine(d+'/db',clock=lambda:clock[0]) as e:
            for pid,version in [('p','v'),('p/other','w')]:
                e.register(pid,dict(review_budget=1,look_seconds=1));e.record_prediction(PredictionEvent(version,'x',clock[0],.1,{}));e.admit(pid,'c',version,['x'])
                clock[0]+=timedelta(seconds=1);e.issue(pid,'c',1)
            value=dashboard_snapshot(e,'p')
            self.assertTrue(all(a.get('cohortId') in (None,'p/c') for a in value['activity']))

if __name__=='__main__':unittest.main()
