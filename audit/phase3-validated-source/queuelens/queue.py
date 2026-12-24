"""Durable review jobs with bounded active capacity and expiring worker leases."""
from datetime import datetime,timezone,timedelta
from uuid import uuid4
from .store import AuditStore
from .eventlog import EventConflict,LabelEvent,_utc

class QueueFull(ValueError):
    pass

class ReviewQueue(AuditStore):
    def __init__(self,path="queuelens.sqlite3",capacity=None,*,clock=None):
        super().__init__(path,clock=clock)
        if capacity is not None and (type(capacity) is not int or capacity<1):
            raise ValueError("Capacity must be a positive integer")
        self._db.executescript("""
            CREATE TABLE IF NOT EXISTS review_queue_config (
                id INTEGER PRIMARY KEY CHECK(id=1), capacity INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS review_jobs (
                model_version TEXT NOT NULL,event_id TEXT NOT NULL,block_id TEXT NOT NULL,
                requested_at TEXT NOT NULL,deadline TEXT NOT NULL,priority INTEGER NOT NULL,
                state TEXT NOT NULL,attempts INTEGER NOT NULL DEFAULT 0,
                max_attempts INTEGER NOT NULL,worker TEXT,token TEXT,lease_until TEXT,error TEXT,
                PRIMARY KEY(model_version,event_id),
                FOREIGN KEY(model_version,event_id) REFERENCES predictions(model_version,event_id));
            CREATE INDEX IF NOT EXISTS review_ready ON review_jobs(state,deadline,priority);
        """)
        with self._db:
            self._db.execute("INSERT OR IGNORE INTO review_queue_config VALUES (1,?)",(capacity or 1000,))
        self.capacity=self._db.execute("SELECT capacity FROM review_queue_config").fetchone()[0]
        if capacity is not None and capacity!=self.capacity:
            raise EventConflict("Saved queue capacity differs from requested configuration")

    def _queue_now(self):
        return self._clock() if self._clock is not None else datetime.now(timezone.utc)

    def enqueue(self,version,block_id,deadline,priority=0,max_attempts=3):
        if type(priority) is not int or type(max_attempts) is not int or max_attempts<1:
            raise ValueError("Priority and retry limit must be integers; retry limit positive")
        now=self._queue_now()
        cutoff=_utc(now)
        due=_utc(deadline)
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            rows,draw=self.replay_block(version,block_id,now,include_features=False)
            by_id={r["event_id"]:r for r in rows}
            new=[]
            for audit in draw:
                old=self._db.execute("SELECT * FROM review_jobs WHERE model_version=? AND event_id=?",
                                     (version,audit.event_id)).fetchone()
                if old:
                    if (old["block_id"],old["deadline"],old["priority"],old["max_attempts"])!=(block_id,due,priority,max_attempts):
                        raise EventConflict("Existing review job has different settings")
                else:
                    if by_id[audit.event_id]["label"] is not None:
                        raise ValueError("Review outcome already available")
                    new.append(audit.event_id)
            if new and due<cutoff:
                raise ValueError("New reviews require a future deadline")
            self._recover_expired_leases(cutoff)
            active=self._db.execute("SELECT COUNT(*) FROM review_jobs WHERE state IN ('ready','leased')").fetchone()[0]
            if active+len(new)>self.capacity:
                raise QueueFull("Review queue is full; no requests were added")
            for event_id in new:
                self._db.execute("""INSERT INTO review_jobs
                    (model_version,event_id,block_id,requested_at,deadline,priority,state,max_attempts)
                    VALUES (?,?,?,?,?,?,'ready',?)""",
                    (version,event_id,block_id,cutoff,due,priority,max_attempts))
            if new:self._append_event('queue_admission',version+'/'+block_id,dict(event_ids=new,deadline=due,priority=priority,max_attempts=max_attempts))
            return dict(created=len(new),reused=len(draw)-len(new))

    def _reconcile_labels(self,cutoff):
        self._db.execute("""UPDATE review_jobs SET state='done',error='Completed by external label ingestion'
            WHERE state IN ('ready','leased','failed') AND EXISTS (
            SELECT 1 FROM labels WHERE labels.model_version=review_jobs.model_version
            AND labels.event_id=review_jobs.event_id AND labels.arrival_time<=?)""",(cutoff,))

    def _recover_expired_leases(self,cutoff):
        before={ (r['model_version'],r['event_id']):(r['state'],r['attempts']) for r in self._db.execute("SELECT * FROM review_jobs WHERE state IN ('ready','leased','failed')") }
        self._reconcile_labels(cutoff)
        self._db.execute("""UPDATE review_jobs SET state=CASE WHEN attempts>=max_attempts
            THEN 'failed' ELSE 'ready' END,worker=NULL,token=NULL,lease_until=NULL,
            error='Lease expired' WHERE state='leased' AND lease_until<=?""",(cutoff,))
        for key in before:
            row=self._db.execute('SELECT model_version,event_id,state,attempts FROM review_jobs WHERE model_version=? AND event_id=?',key).fetchone()
            if before.get(key)!=(row['state'],row['attempts']):
                self._append_event('queue_recovery','/'.join(key),dict(row))

    def claim(self,worker,lease_seconds=30):
        if not worker or type(lease_seconds) is not int or not 1<=lease_seconds<=3600:
            raise ValueError("Worker and lease duration from 1 to 3600 seconds required")
        now=self._queue_now()
        cutoff=_utc(now)
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            self._recover_expired_leases(cutoff)
            row=self._db.execute("""SELECT * FROM review_jobs WHERE state='ready'
                ORDER BY deadline,priority DESC,requested_at,model_version,event_id LIMIT 1""").fetchone()
            if row is None:
                return None
            token=uuid4().hex
            expiry=_utc(now+timedelta(seconds=lease_seconds))
            self._db.execute("""UPDATE review_jobs SET state='leased',attempts=attempts+1,
                worker=?,token=?,lease_until=? WHERE model_version=? AND event_id=?""",
                (worker,token,expiry,row["model_version"],row["event_id"]))
            self._append_event('queue_claim',row['model_version']+'/'+row['event_id'],dict(worker=worker,lease_until=expiry,attempt=row['attempts']+1))
            # Return prediction references, keeping feature payloads out of the queue.
            return dict(model_version=row["model_version"],event_id=row["event_id"],
                        block_id=row["block_id"],token=token,lease_until=expiry,
                        deadline=row["deadline"],attempt=row["attempts"]+1)

    def complete(self,version,event_id,token,label):
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            job=self._db.execute("SELECT * FROM review_jobs WHERE model_version=? AND event_id=?",
                                 (version,event_id)).fetchone()
            if job is None:
                raise KeyError("Unknown review job")
            now=self._queue_now()
            if job["token"]!=token or job["state"] not in ("leased","done"):
                raise EventConflict("Review lease token is invalid")
            if job["state"]=="done":
                existing=self._db.execute("""SELECT label FROM labels WHERE model_version=?
                    AND event_id=? AND revision=1""",(version,event_id)).fetchone()
                if type(label) is not int or existing is None or existing[0]!=label:
                    raise EventConflict("Completion retry has different outcome")
                return dict(created=False,state="done")
            if job["lease_until"]<=_utc(now):
                raise EventConflict("Review lease has expired")
            existing=self._db.execute("""SELECT arrival_time,label,revision FROM labels
                WHERE model_version=? AND event_id=? ORDER BY revision DESC LIMIT 1""",
                (version,event_id)).fetchone()
            if existing is not None:
                if type(label) is not int or existing["label"]!=label or existing["arrival_time"]>_utc(now):
                    raise EventConflict("External label conflicts with review completion")
                created=False
            else:
                created=self._record_label(LabelEvent(version,event_id,now,label))
            self._db.execute("UPDATE review_jobs SET state='done',error=NULL WHERE model_version=? AND event_id=?",
                             (version,event_id))
            self._append_event("queue_completion",version+"/"+event_id,dict(label=label,created=created))
            return dict(created=created,state="done")

    def fail(self,version,event_id,token,message):
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            row=self._db.execute("SELECT * FROM review_jobs WHERE model_version=? AND event_id=?",
                                 (version,event_id)).fetchone()
            if row is None:
                raise KeyError("Unknown review job")
            if row["state"]!="leased" or row["token"]!=token or row["lease_until"]<=_utc(self._queue_now()):
                raise EventConflict("Review lease is invalid or expired")
            state="failed" if row["attempts"]>=row["max_attempts"] else "ready"
            self._db.execute("""UPDATE review_jobs SET state=?,error=?,token=NULL,worker=NULL,
                lease_until=NULL WHERE model_version=? AND event_id=?""",
                (state,str(message)[:512],version,event_id))
            self._append_event("queue_failure",version+"/"+event_id,dict(state=state,error=str(message)[:512]))
            return dict(state=state)

    def status(self):
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            self._recover_expired_leases(_utc(self._queue_now()))
        counts={state:0 for state in ("ready","leased","done","failed")}
        counts.update({r["state"]:r["n"] for r in self._db.execute(
            "SELECT state,COUNT(*) n FROM review_jobs GROUP BY state")})
        overdue=self._db.execute("""SELECT COUNT(*) FROM review_jobs
            WHERE state IN ('ready','leased') AND deadline<?""",(_utc(self._queue_now()),)).fetchone()[0]
        return dict(capacity=self.capacity,counts=counts,overdue=overdue,
                    active=counts["ready"]+counts["leased"])
