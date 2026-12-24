from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone,timedelta
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from queuelens.queue import ReviewQueue,QueueFull
from queuelens import PredictionEvent
from queuelens.eventlog import EventConflict

class QueueChecks(unittest.TestCase):
    def setUp(self):
        self.folder=TemporaryDirectory()
        self.path=self.folder.name+"/db"
        self.now=datetime.now(timezone.utc)
        self.deadline=self.now+timedelta(hours=1)
        with ReviewQueue(self.path,capacity=4) as queue:
            for i in range(6):
                queue.record_prediction(PredictionEvent("v",str(i),self.now,.1,{}))
            queue.create_block("v","a",["0","1"],self.now,2)
            queue.create_block("v","b",["2","3"],self.now,2)
            queue.create_block("v","c",["4","5"],self.now,2)

    def tearDown(self):
        self.folder.cleanup()

    def test_capacity_and_atomic_admission(self):
        with ReviewQueue(self.path) as queue:
            queue.enqueue("v","a",self.deadline)
            queue.enqueue("v","b",self.deadline)
            with self.assertRaises(QueueFull):queue.enqueue("v","c",self.deadline)
            self.assertEqual(queue.status()["active"],4)

    def test_claim_is_exclusive_and_completion_is_idempotent(self):
        with ReviewQueue(self.path) as queue:queue.enqueue("v","a",self.deadline)
        def claim(i):
            with ReviewQueue(self.path) as queue:return queue.claim(str(i))
        with ThreadPoolExecutor(max_workers=4) as pool:
            jobs=[j for j in pool.map(claim,range(4)) if j]
        self.assertEqual(len(jobs),2)
        self.assertEqual(len({j["event_id"] for j in jobs}),2)
        job=jobs[0]
        with ReviewQueue(self.path) as queue:
            self.assertTrue(queue.complete("v",job["event_id"],job["token"],1)["created"])
            self.assertFalse(queue.complete("v",job["event_id"],job["token"],1)["created"])
            with self.assertRaises(EventConflict):queue.complete("v",job["event_id"],job["token"],0)

    def test_lease_recovery_rejects_stale_owner(self):
        with ReviewQueue(self.path) as queue:
            queue.enqueue("v","a",self.deadline,max_attempts=2)
            first=queue.claim("first",1)
        later=self.now+timedelta(minutes=1)
        class Later(datetime):
            @classmethod
            def now(cls,tz=None):return later
        with patch("queuelens.queue.datetime",Later):
            with ReviewQueue(self.path) as queue:
                recovered=queue.claim("second",1)
                self.assertEqual(recovered["event_id"],first["event_id"])
                self.assertNotEqual(recovered["token"],first["token"])
                with self.assertRaises(EventConflict):
                    queue.complete("v",first["event_id"],first["token"],1)
                self.assertEqual(queue.fail("v",recovered["event_id"],recovered["token"],"failed")["state"],"failed")

    def test_external_label_releases_capacity(self):
        from queuelens import LabelEvent
        with ReviewQueue(self.path) as queue:
            queue.enqueue("v","a",self.deadline)
            queue.record_label(LabelEvent("v","0",self.now,1))
            self.assertEqual(queue.status()["counts"]["done"],1)
            self.assertEqual(queue.status()["active"],1)

    def test_retries_after_deadline_reuse_existing_jobs(self):
        with ReviewQueue(self.path) as queue:
            queue.enqueue("v","a",self.deadline)
        later=self.deadline+timedelta(hours=1)
        class Later(datetime):
            @classmethod
            def now(cls,tz=None):return later
        with patch("queuelens.queue.datetime",Later):
            with ReviewQueue(self.path) as queue:
                result=queue.enqueue("v","a",self.deadline)
                self.assertEqual(result,dict(created=0,reused=2))

    def test_earlier_deadline_precedes_priority(self):
        with ReviewQueue(self.path) as queue:
            queue.enqueue("v","b",self.deadline,priority=100)
            queue.enqueue("v","a",self.deadline-timedelta(minutes=10),priority=0)
            self.assertEqual(queue.claim("worker")["block_id"],"a")

if __name__=="__main__":unittest.main()
