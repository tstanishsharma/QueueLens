"""Persist fixed audit blocks alongside the prediction event log."""
import json
from math import isfinite
from datetime import datetime, timedelta, timezone
from .eventlog import EventLog, EventConflict, _utc
from .adaptive import GroupHistory, allocate_adaptive
from .sampling import Candidate, AuditSelection, allocate_audits

class AuditStore(EventLog):
    def __init__(self, path="queuelens.sqlite3", *, clock=None):
        super().__init__(path,clock=clock)
        self._db.execute("""CREATE TABLE IF NOT EXISTS audit_blocks (
            model_version TEXT NOT NULL, block_id TEXT NOT NULL,
            request_time TEXT NOT NULL, specification TEXT NOT NULL,
            selections TEXT NOT NULL, PRIMARY KEY(model_version, block_id))""")
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            columns={r["name"] for r in self._db.execute("PRAGMA table_info(audit_blocks)")}
            if "recorded_at" not in columns:
                self._db.execute("ALTER TABLE audit_blocks ADD COLUMN recorded_at TEXT")
                self._db.execute("UPDATE audit_blocks SET recorded_at=?",(_utc(self._now()),))
            for op in ("UPDATE","DELETE"):
                self._db.execute(f"""CREATE TRIGGER IF NOT EXISTS audit_blocks_no_{op.lower()}
                    BEFORE {op} ON audit_blocks BEGIN
                    SELECT RAISE(ABORT,'Audit designs are append-only'); END""")
        self._db.commit()

    def create_block(self, version, block_id, event_ids, request_time, budget,
                     policy="uniform", seed=0):
        """Freeze membership and sample transactionally. Identical retries reuse draw."""
        if type(budget) is not int or budget < 1 or type(seed) is not int:
            raise ValueError("Positive integer budget and integer seed required")
        event_ids = sorted(event_ids)
        if not event_ids or len(event_ids) != len(set(event_ids)):
            raise ValueError("Block requires distinct prediction IDs")
        timestamp = _utc(request_time)
        specification = json.dumps([event_ids, budget, policy, seed])
        # Serialize check-and-create across independent SQLite connections.
        try:
            self._db.execute("BEGIN IMMEDIATE")
            old = self._db.execute(
                "SELECT * FROM audit_blocks WHERE model_version=? AND block_id=?",
                (version, block_id)).fetchone()
            if old:
                if old["specification"] != specification or old["request_time"] != timestamp:
                    raise EventConflict("Block ID reused with different audit design")
                selections = [AuditSelection(**item) for item in json.loads(old["selections"])]
            else:
                visible = {row["event_id"]: row for row in self.replay(version, request_time,event_ids,include_features=False)}
                if any(event_id not in visible for event_id in event_ids):
                    raise ValueError("All block predictions must exist by request time")
                self._reject_known_outcomes(version,event_ids)
                if any(row["label"] is not None for row in visible.values()):
                    raise ValueError("Audit design must be fixed before block labels arrive")
                selections = allocate_audits(
                    [Candidate(event_id, int(visible[event_id]["probability"] >= .5))
                     for event_id in event_ids],
                    budget, block_id=block_id, policy=policy, seed=seed)
                self._db.execute("INSERT INTO audit_blocks (model_version,block_id,request_time,specification,selections,recorded_at) VALUES (?,?,?,?,?,?)",
                    (version, block_id, timestamp, specification,
                     json.dumps([item.__dict__ for item in selections]),_utc(self._now())))
            self._db.commit()
            return selections
        except Exception:
            self._db.rollback()
            raise

    def _reject_known_outcomes(self,version,ids):
        for offset in range(0,len(ids),500):
            chunk=ids[offset:offset+500]
            query="SELECT 1 FROM labels WHERE model_version=? AND event_id IN ("+",".join("?" for _ in chunk)+") LIMIT 1"
            if self._db.execute(query,[version,*chunk]).fetchone():
                raise ValueError("Cannot choose a new draw after any target label has been ingested")

    def replay_block(self, version, block_id, as_of: datetime, include_features=True, *, knowledge_as_of=None):
        block = self._db.execute(
            "SELECT * FROM audit_blocks WHERE model_version=? AND block_id=?",
            (version, block_id)).fetchone()
        if block is None:
            raise KeyError("Unknown audit block")
        if _utc(as_of) < block["request_time"]:
            raise ValueError("Audit block had not been requested at as_of time")
        if knowledge_as_of is not None and block["recorded_at"] > _utc(knowledge_as_of):
            raise ValueError("Audit block was not recorded by the knowledge cutoff")
        members = set(json.loads(block["specification"])[0])
        rows = self.replay(version,as_of,members,include_features=include_features,knowledge_as_of=knowledge_as_of)
        if len(rows)!=len(members):
            raise ValueError("Complete fixed population is not visible at this cutoff")
        return rows, [AuditSelection(**item) for item in json.loads(block["selections"])]


    def create_adaptive_block(self, version, block_id, event_ids, request_time,
                              budget, seed=0, horizon_seconds=100, history_weight=1.0):
        """Freeze history at request time and persist the complete adaptive draw."""
        if type(horizon_seconds) is not int or horizon_seconds <= 0:
            raise ValueError("Review horizon must be a positive integer")
        if not isfinite(history_weight) or not 0 <= history_weight <= 1:
            raise ValueError("history_weight must be finite and in [0,1]")
        ids = sorted(event_ids)
        if not ids or len(ids) != len(set(ids)):
            raise ValueError("Require unique prediction IDs")
        timestamp = _utc(request_time)
        spec_values = [ids,budget,"adaptive",seed,horizon_seconds]
        if history_weight != 1.0:
            spec_values.append(history_weight)
        spec = json.dumps(spec_values)
        try:
            self._db.execute("BEGIN IMMEDIATE")
            old = self._db.execute("SELECT * FROM audit_blocks WHERE model_version=? AND block_id=?",
                                    (version,block_id)).fetchone()
            if old:
                if old["specification"] != spec or old["request_time"] != timestamp:
                    raise EventConflict("Adaptive block design differs from saved design")
                self._db.commit()
                return [AuditSelection(**item) for item in json.loads(old["selections"])]
            self._reject_known_outcomes(version,ids)
            current = {r["event_id"]:r for r in self.replay(version,request_time,ids,include_features=False)}
            if any(i not in current or current[i]["label"] is not None for i in ids):
                raise ValueError("Current predictions must exist and have no visible labels")
            counts = {h:[0,0,0] for h in (0,1)}
            used = []
            prior = self._db.execute("SELECT * FROM audit_blocks WHERE model_version=? AND request_time<?",
                                     (version,timestamp)).fetchall()
            for block in prior:
                members = json.loads(block["specification"])[0]
                if set(members).intersection(ids):
                    raise ValueError("Current and historical blocks must be disjoint")
                deadline = datetime.fromisoformat(block["request_time"])+timedelta(seconds=horizon_seconds)
                if _utc(deadline) > timestamp:
                    continue
                selections = json.loads(block["selections"])
                visible = {r["event_id"]:r for r in self.replay(version,deadline,
                    [item["event_id"] for item in selections],include_features=False)}
                for selection in selections:
                    if selection["event_id"] in used:
                        raise ValueError("Historical audit draws overlap")
                    used.append(selection["event_id"])
                    row = visible[selection["event_id"]]
                    h = int(row["probability"] >= .5)
                    counts[h][0] += 1
                    if row["label"] is not None:
                        counts[h][1] += 1
                        counts[h][2] += int(h != row["label"])
            history = {h:GroupHistory((wrong+1)/(returned+2),(returned+1)/(requested+2))
                       for h,(requested,returned,wrong) in counts.items()}
            draw = allocate_adaptive([Candidate(i,int(current[i]["probability"]>=.5)) for i in ids],
                                      budget,block_id=block_id,history=history,seed=seed,history_weight=history_weight)
            self._db.execute("""CREATE TABLE IF NOT EXISTS adaptive_history (
                model_version TEXT,block_id TEXT, snapshot TEXT,
                PRIMARY KEY(model_version,block_id))""")
            snapshot = json.dumps(dict(counts=counts,source_event_ids=used,
                                      cutoff=timestamp,horizon_seconds=horizon_seconds,history_weight=history_weight))
            self._db.execute("INSERT INTO adaptive_history VALUES (?,?,?)",(version,block_id,snapshot))
            self._db.execute("INSERT INTO audit_blocks (model_version,block_id,request_time,specification,selections,recorded_at) VALUES (?,?,?,?,?,?)",
                             (version,block_id,timestamp,spec,json.dumps([a.__dict__ for a in draw]),_utc(self._now())))
            self._db.commit()
            return draw
        except Exception:
            self._db.rollback()
            raise
