"""Restartable local scheduled-check worker."""
import argparse
from datetime import datetime, timezone
import json
import logging
import math
import os
import sqlite3
import time
from .schedule import MonitorStore
from .eventlog import _utc

def run_due(database):
    """Attempt all due unfinished checks, preserving failures for later retry."""
    outcomes = []
    with MonitorStore(database) as store:
        store._db.execute("""CREATE TABLE IF NOT EXISTS monitor_failures (
            plan_id TEXT NOT NULL, check_index INTEGER NOT NULL,
            attempted_at TEXT NOT NULL, error TEXT NOT NULL,
            PRIMARY KEY(plan_id, check_index))""")
        store._db.commit()
        plans = store._db.execute("SELECT plan_id,specification FROM monitor_plans").fetchall()
        now = _utc(datetime.now(timezone.utc))
        for plan in plans:
            checks = json.loads(plan["specification"])["checks"]
            for index, check in enumerate(checks):
                completed = store._db.execute(
                    "SELECT 1 FROM monitor_results WHERE plan_id=? AND check_index=?",
                    (plan["plan_id"],index)).fetchone()
                if completed or check["as_of"] > now:
                    continue
                try:
                    result = store.run_check(plan["plan_id"],index)
                    with store._db:
                        store._db.execute("DELETE FROM monitor_failures WHERE plan_id=? AND check_index=?",
                                          (plan["plan_id"],index))
                    outcomes.append(result)
                except (ValueError,KeyError,sqlite3.Error) as error:
                    with store._db:
                        store._db.execute("INSERT OR REPLACE INTO monitor_failures VALUES (?,?,?,?)",
                                          (plan["plan_id"],index,now,str(error)))
                    logging.warning("Plan %s check %s failed: %s",plan["plan_id"],index,error)
    # The research engine skips unused deterministic grid looks without reclaiming
    # their allowance. Every issued look retains its original availability cutoff.
    from .engine import ResearchEngine
    with ResearchEngine(database) as engine:
        outcomes.extend(engine.run_due())
    return outcomes

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database",default=os.environ.get("QUEUELENS_DB","queuelens.sqlite3"))
    parser.add_argument("--interval",type=float,default=5)
    parser.add_argument("--once",action="store_true")
    args = parser.parse_args()
    if not math.isfinite(args.interval) or args.interval <= 0:
        parser.error("interval must be positive and finite")
    logging.basicConfig(level=logging.INFO)
    try:
        while True:
            for result in run_due(args.database):
                logging.info("Completed %s",json.dumps(result))
            if args.once:
                break
            time.sleep(args.interval)
    except KeyboardInterrupt:
        logging.info("Worker stopped")

if __name__ == "__main__":
    main()
