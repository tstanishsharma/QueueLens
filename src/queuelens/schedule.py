"""Immutable finite monitoring plans with equal error allocation per check."""
from dataclasses import asdict
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from hashlib import sha256
from .eventlog import EventConflict, _utc
from .store import AuditStore
from .rolling import decide_window
from .decision import decide

class MonitorStore(AuditStore):
    def __init__(self, path="queuelens.sqlite3"):
        super().__init__(path)
        self._db.executescript("""
            CREATE TABLE IF NOT EXISTS monitor_plans (
                plan_id TEXT PRIMARY KEY, created_at TEXT NOT NULL,
                specification TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS monitor_results (
                plan_id TEXT NOT NULL REFERENCES monitor_plans(plan_id),
                check_index INTEGER NOT NULL, result TEXT NOT NULL,
                PRIMARY KEY(plan_id, check_index));
        """)

        for table in ("monitor_plans","monitor_results"):
            for op in ("UPDATE","DELETE"):
                self._db.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_{op.lower()}
                    BEFORE {op} ON {table} BEGIN
                    SELECT RAISE(ABORT,'Monitoring records are append-only'); END""")
        self._db.commit()

    def register_plan(self, plan_id, version, checks, threshold=.3, alpha=.05,
                      bound="hoeffding"):
        """Checks are ordered {as_of, block_ids} entries chosen before outcomes."""
        if not plan_id or not version or not checks:
            raise ValueError("Plan, model and checks are required")
        if not math.isfinite(threshold) or not 0 <= threshold <= 1 or not 0 < alpha < 1:
            raise ValueError("Invalid threshold or alpha")
        if bound not in ("hoeffding", "kl"):
            raise ValueError("Unknown bound")
        normalized = []
        for check in checks:
            ids = check["block_ids"]
            if not ids or any(not isinstance(i,str) or not i for i in ids) or len(ids)!=len(set(ids)):
                raise ValueError("Each check requires distinct nonempty block IDs")
            normalized.append(dict(as_of=_utc(datetime.fromisoformat(check["as_of"])),
                                   block_ids=list(ids)))
        times = [c["as_of"] for c in normalized]
        if times != sorted(set(times)):
            raise ValueError("Check times must be strictly increasing")
        spec = json.dumps(dict(version=version,checks=normalized,threshold=threshold,
                               alpha=alpha,bound=bound,protocol_version=2),sort_keys=True)
        try:
            self._db.execute("BEGIN IMMEDIATE")
            old = self._db.execute("SELECT specification FROM monitor_plans WHERE plan_id=?",
                                   (plan_id,)).fetchone()
            if old:
                if old[0] != spec:
                    raise EventConflict("Monitoring plan cannot be changed")
            else:
                created = _utc(datetime.now(timezone.utc))
                if times[0] <= created:
                    raise ValueError("Register a plan before its first scheduled check")
                target_ids=set()
                for block_id in {b for check in normalized for b in check["block_ids"]}:
                    block=self._db.execute("SELECT * FROM audit_blocks WHERE model_version=? AND block_id=?",
                                           (version,block_id)).fetchone()
                    if block is None:
                        raise ValueError("All target blocks must be frozen before registering a plan")
                    target_ids.update(json.loads(block["specification"])[0])
                for check in normalized:
                    members=set()
                    designs=[]
                    for block_id in check["block_ids"]:
                        block=self._db.execute("SELECT * FROM audit_blocks WHERE model_version=? AND block_id=?",
                                               (version,block_id)).fetchone()
                        if block["request_time"]>check["as_of"]:
                            raise ValueError("A check cannot precede its batch request time")
                        ids=set(json.loads(block["specification"])[0])
                        if members.intersection(ids):
                            raise ValueError("Plan window populations must be disjoint")
                        members.update(ids)
                        draw=json.loads(block["selections"])
                        if not draw:
                            raise ValueError("Plan batches require positive review budgets")
                        designs.append((block,draw))
                    if len(members)>10000:
                        raise ValueError("A scheduled window may contain at most 10000 predictions")
                    if len(designs)>1 and any(draw[0]["policy"]!="uniform" for _,draw in designs):
                        raise ValueError("Multiple-batch checks require uniform draws")
                    if bound=="kl":
                        if any(draw[0]["policy"]!="uniform" for _,draw in designs):
                            raise ValueError("KL checks require uniform draws")
                        fractions=[len(draw)/len(json.loads(block["specification"])[0]) for block,draw in designs]
                        if not all(math.isclose(f,fractions[0]) for f in fractions):
                            raise ValueError("KL checks require equal sampling fractions")
                    seeds=[draw[0]["seed"] for block,draw in designs if len(draw)<len(json.loads(block["specification"])[0])]
                    if len(seeds)!=len(set(seeds)):
                        raise ValueError("Plan window reuses a non-census random stream")
                target_ids=sorted(target_ids)
                for offset in range(0,len(target_ids),500):
                    chunk=target_ids[offset:offset+500]
                    placeholders=",".join("?" for _ in chunk)
                    known=self._db.execute("SELECT 1 FROM labels WHERE model_version=? AND event_id IN ("+
                                           placeholders+") LIMIT 1",[version,*chunk]).fetchone()
                    if known:
                        raise ValueError("Register a plan before recording labels for its target batches")
                self._db.execute("INSERT INTO monitor_plans VALUES (?,?,?)",(plan_id,created,spec))
            self._db.commit()
        except Exception:
            self._db.rollback()
            raise
        return dict(plan_id=plan_id,checks=len(checks),alpha_per_check=alpha/len(checks))

    def run_check(self, plan_id, index):
        if type(index) is not int or index < 0:
            raise ValueError("Check index must be a nonnegative integer")
        try:
            self._db.execute("BEGIN IMMEDIATE")
            saved = self._db.execute("SELECT result FROM monitor_results WHERE plan_id=? AND check_index=?",
                                     (plan_id,index)).fetchone()
            if saved:
                self._db.commit()
                return json.loads(saved[0])
            plan = self._db.execute("SELECT specification FROM monitor_plans WHERE plan_id=?",
                                    (plan_id,)).fetchone()
            if plan is None:
                raise KeyError("Unknown monitoring plan")
            spec = json.loads(plan[0])
            if type(index) is not int or not 0 <= index < len(spec["checks"]):
                raise ValueError("Check index is outside the plan")
            if spec.get("protocol_version") != 2:
                raise ValueError("Legacy plan lacks an operational time contract; register a new plan")
            check = spec["checks"][index]
            if check["as_of"] > _utc(datetime.now(timezone.utc)):
                raise ValueError("Scheduled check is not due yet")
            blocks = [self.replay_block(spec["version"],b,datetime.fromisoformat(check["as_of"]),include_features=False,
                                        knowledge_as_of=datetime.fromisoformat(check["as_of"]))
                      for b in check["block_ids"]]
            ids = [row["event_id"] for rows,_ in blocks for row in rows]
            if len(ids)!=len(set(ids)):
                raise ValueError("Window blocks must be disjoint")
            allowance = spec["alpha"]/len(spec["checks"])
            single_stratified = len(blocks)==1 and blocks[0][1][0].policy != "uniform"
            if single_stratified:
                if spec["bound"] != "hoeffding":
                    raise ValueError("Adaptive or stratified checks require the Hoeffding bound")
                decision = decide(*blocks[0],threshold=spec["threshold"],alpha=allowance)
            else:
                decision = decide_window(blocks,threshold=spec["threshold"],
                                         alpha=allowance,bound=spec["bound"])
            result = dict(plan_id=plan_id,check_index=index,as_of=check["as_of"],
                          alpha=allowance,decision=asdict(decision),
                          replay_mode="as_known_at_check",knowledge_as_of=check["as_of"],
                          input_sha256=sha256(json.dumps(
                              [dict(rows=rows,audits=[asdict(a) for a in draw]) for rows,draw in blocks],
                              sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest(),
                          implementation_hashes={name:sha256((Path(__file__).parent/name).read_bytes()).hexdigest()
                              for name in ("risk.py","decision.py","rolling.py","schedule.py","eventlog.py","store.py")},
                          scope="Finite registered plan only; additional plans and exploratory windows are not jointly controlled")
            self._db.execute("INSERT INTO monitor_results VALUES (?,?,?)",
                             (plan_id,index,json.dumps(result)))
            self._db.commit()
            return result
        except Exception:
            self._db.rollback()
            raise

    def plan_status(self, plan_id):
        plan = self._db.execute("SELECT * FROM monitor_plans WHERE plan_id=?",(plan_id,)).fetchone()
        if plan is None:
            raise KeyError("Unknown monitoring plan")
        spec = json.loads(plan["specification"])
        results = {row["check_index"]:json.loads(row["result"]) for row in
                   self._db.execute("SELECT * FROM monitor_results WHERE plan_id=?",(plan_id,))}
        has_failures = self._db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='monitor_failures'").fetchone()
        failures = {}
        if has_failures:
            failures = {row["check_index"]:dict(row) for row in self._db.execute(
                "SELECT * FROM monitor_failures WHERE plan_id=?",(plan_id,))}
        now = _utc(datetime.now(timezone.utc))
        checks = []
        for index, check in enumerate(spec["checks"]):
            state = "scheduled" if check["as_of"] > now else "due"
            if index in failures:
                state = "retry_pending"
            if index in results:
                state = "completed"
            checks.append(dict(index=index, **check, state=state,
                               result=results.get(index),failure=failures.get(index)))
        return dict(plan_id=plan_id,created_at=plan["created_at"],
                    alpha=spec["alpha"],alpha_per_check=spec["alpha"]/len(checks),checks=checks)
