from datetime import datetime,timezone
import unittest
from queuelens import AuditSelection
from queuelens.diagnostics import diagnose

class EvidenceChecks(unittest.TestCase):
    def test_pending_high_and_low_evidence(self):
        timestamp=datetime.now(timezone.utc).isoformat()
        rows=[dict(model_version="v",event_id=str(i),event_time=timestamp,
                   probability=.1,label=None,arrival_time=None) for i in range(4)]
        draw=[AuditSelection(str(i),"all",1.,"b","uniform",0) for i in range(4)]
        self.assertEqual(diagnose([(rows,draw)])["assessment"],"monitoring_limited_by_pending_feedback")
        for row in rows:row.update(label=1,arrival_time=timestamp)
        self.assertEqual(diagnose([(rows,draw)])["assessment"],"high_error_evidence")
        for row in rows:row["label"]=0
        self.assertEqual(diagnose([(rows,draw)])["assessment"],"error_within_limit")

if __name__=="__main__":unittest.main()
