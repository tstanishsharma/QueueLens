"""Append-only SQLite event log for predictions and delayed labels.

This module stores data required for reproducible replay. It intentionally does
not calculate model accuracy or reveal labels before their arrival timestamp.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sqlite3
from typing import Any


def _utc(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamps must include a timezone")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


def _json(value: Any) -> str:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("features must be JSON-serializable finite values") from exc


@dataclass(frozen=True)
class PredictionEvent:
    model_version: str
    event_id: str
    event_time: datetime
    probability: float
    features: dict[str, Any]


@dataclass(frozen=True)
class LabelEvent:
    model_version: str
    event_id: str
    arrival_time: datetime
    label: int
    revision: int = 1


class EventConflict(ValueError):
    """An ID was reused with different event contents."""


class EventLog:
    """SQLite-backed event log with idempotent writes and as-of replay."""

    def __init__(self, path: str | Path = "queuelens.sqlite3", *, clock=None) -> None:
        self._clock=clock
        self.path = str(path)
        self._db = sqlite3.connect(self.path)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.execute("PRAGMA journal_mode = WAL")
        self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS predictions (
                model_version TEXT NOT NULL,
                event_id TEXT NOT NULL,
                event_time TEXT NOT NULL,
                probability REAL NOT NULL CHECK(probability >= 0 AND probability <= 1),
                features_json TEXT NOT NULL,
                PRIMARY KEY (model_version, event_id)
            );
            CREATE INDEX IF NOT EXISTS predictions_by_time
                ON predictions(model_version, event_time);
            CREATE TABLE IF NOT EXISTS labels (
                model_version TEXT NOT NULL,
                event_id TEXT NOT NULL,
                revision INTEGER NOT NULL CHECK(revision > 0),
                arrival_time TEXT NOT NULL,
                label INTEGER NOT NULL CHECK(label IN (0, 1)),
                PRIMARY KEY (model_version, event_id, revision),
                FOREIGN KEY (model_version, event_id)
                    REFERENCES predictions(model_version, event_id)
            );
            CREATE INDEX IF NOT EXISTS labels_by_arrival
                ON labels(model_version, arrival_time);
            """
        )
        # Migrate old databases conservatively. Their original ingestion times
        # are unknowable, so old rows become operationally visible at migration.
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            for table in ("predictions", "labels"):
                columns = {r["name"] for r in self._db.execute(f"PRAGMA table_info({table})")}
                if "recorded_at" not in columns:
                    self._db.execute(f"ALTER TABLE {table} ADD COLUMN recorded_at TEXT")
                    self._db.execute(f"UPDATE {table} SET recorded_at=?", (_utc(self._now()),))
                for operation in ("UPDATE", "DELETE"):
                    self._db.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_{operation.lower()}
                        BEFORE {operation} ON {table} BEGIN
                        SELECT RAISE(ABORT, 'Event rows are append-only'); END""")
        self._db.commit()
        from .ledger import install
        install(self._db)

    def _now(self):
        return self._clock() if self._clock is not None else datetime.now(timezone.utc)

    def _append_event(self,kind,key,payload):
        from .ledger import append
        return append(self._db,kind,key,payload,_utc(self._now()))

    def close(self) -> None:
        self._db.close()

    def __enter__(self) -> EventLog:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def record_prediction(self, event: PredictionEvent) -> bool:
        """Save once. Return False for an identical retry, conflict on mismatch."""
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            return self._record_prediction(event)

    def record_predictions(self, events) -> list[bool]:
        """Commit a whole batch or roll back every newly inserted prediction."""
        events = list(events)
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            return [self._record_prediction(event) for event in events]

    def _record_prediction(self, event: PredictionEvent) -> bool:
        if not isinstance(event.model_version,str) or not isinstance(event.event_id,str) or not event.model_version or not event.event_id:
            raise ValueError("model_version and event_id must be non-empty")
        if not math.isfinite(event.probability) or not 0 <= event.probability <= 1:
            raise ValueError("probability must be finite and between 0 and 1")
        if not isinstance(event.features,dict):
            raise ValueError("features must be a JSON object")
        timestamp = _utc(event.event_time)
        features = _json(event.features)
        key = (event.model_version, event.event_id)
        values = (*key, timestamp, float(event.probability), features)
        old = self._db.execute(
            "SELECT event_time, probability, features_json FROM predictions "
            "WHERE model_version=? AND event_id=?", key
        ).fetchone()
        if old is None:
            self._db.execute(
                "INSERT INTO predictions (model_version,event_id,event_time,probability,features_json,recorded_at) "
                "VALUES (?, ?, ?, ?, ?, ?)", (*values, _utc(self._now()))
            )
            self._append_event('prediction',':'.join(key),dict(model_version=event.model_version,event_id=event.event_id,
                event_time=timestamp,probability=event.probability,features=event.features))
            return True
        if tuple(old) != values[2:]:
            raise EventConflict(f"prediction ID already exists with different contents: {key}")
        return False


    def record_label(self, event: LabelEvent) -> bool:
        """Append a label revision; identical retries are idempotent."""
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            return self._record_label(event)

    def record_labels(self, events) -> list[bool]:
        """Commit all label revisions together or roll back newly inserted rows."""
        events = list(events)
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            return [self._record_label(event) for event in events]

    def _record_label(self, event: LabelEvent) -> bool:
        if not isinstance(event.model_version,str) or not isinstance(event.event_id,str) or not event.model_version or not event.event_id:
            raise ValueError("model_version and event_id must be non-empty")
        if type(event.label) is not int or event.label not in (0, 1):
            raise ValueError("label must be integer 0 or 1")
        if type(event.revision) is not int or event.revision < 1:
            raise ValueError("revision must be a positive integer")
        values = (event.model_version, event.event_id, event.revision,
                  _utc(event.arrival_time), event.label)
        prior = self._db.execute(
            "SELECT event_time FROM predictions WHERE model_version=? AND event_id=?",
            values[:2],
        ).fetchone()
        if prior is None:
            raise KeyError(f"label arrived for unknown prediction: {values[:2]}")
        if values[3] < prior["event_time"]:
            raise ValueError("Label arrival cannot precede prediction time")
        old = self._db.execute(
            "SELECT arrival_time, label FROM labels "
            "WHERE model_version=? AND event_id=? AND revision=?", values[:3]
        ).fetchone()
        if old is None:
            inconsistent = self._db.execute("""SELECT 1 FROM labels
                WHERE model_version=? AND event_id=? AND
                ((revision < ? AND arrival_time >= ?) OR
                 (revision > ? AND arrival_time <= ?)) LIMIT 1""",
                (*values[:2], event.revision, values[3], event.revision, values[3])).fetchone()
            if inconsistent:
                raise ValueError("Revision numbers must increase with label arrival time")
            self._db.execute("INSERT INTO labels "
                "(model_version,event_id,revision,arrival_time,label,recorded_at) VALUES (?,?,?,?,?,?)",
                (*values, _utc(self._now())))
            self._append_event('label',':'.join(map(str,values[:3])),dict(model_version=event.model_version,
                event_id=event.event_id,revision=event.revision,arrival_time=values[3],label=event.label))
            return True
        if tuple(old) != values[3:]:
            raise EventConflict(f"label revision already exists with different contents: {values[:3]}")
        return False


    def replay(self, model_version: str, as_of: datetime, event_ids=None,
               include_features=True, *, knowledge_as_of: datetime | None = None):
        """Event-time retrospective view; optional ingestion cutoff for operational replay.

        Without knowledge_as_of this intentionally reconstructs supplied event
        timestamps using all records currently stored. It is not an as-known-then
        claim. Operational checks always supply a trusted ingestion cutoff.
        """
        cutoff = _utc(as_of)
        known = None if knowledge_as_of is None else _utc(knowledge_as_of)
        ids = None if event_ids is None else sorted(set(event_ids))
        if ids == []:
            return []
        own_transaction = not self._db.in_transaction
        if own_transaction:
            self._db.execute("BEGIN")
        try:
            result = []
            chunks = [None] if ids is None else [ids[i:i+500] for i in range(0,len(ids),500)]
            features = "p.features_json" if include_features else "'{}' AS features_json"
            for chunk in chunks:
                label_visibility = " AND l2.recorded_at <= ?" if known else ""
                query = f"""SELECT p.model_version,p.event_id,p.event_time,p.probability,
                    {features},l.arrival_time,l.label,l.revision
                    FROM predictions p LEFT JOIN labels l ON l.model_version=p.model_version
                    AND l.event_id=p.event_id AND l.revision=(SELECT MAX(l2.revision)
                        FROM labels l2 WHERE l2.model_version=p.model_version
                        AND l2.event_id=p.event_id AND l2.arrival_time <= ? {label_visibility})
                    WHERE p.model_version=? AND p.event_time <= ?"""
                parameters = [cutoff]
                if known:
                    parameters.append(known)
                parameters.extend([model_version,cutoff])
                if known:
                    query += " AND p.recorded_at <= ?"
                    parameters.append(known)
                if chunk is not None:
                    query += " AND p.event_id IN ("+",".join("?" for _ in chunk)+")"
                    parameters.extend(chunk)
                for row in self._db.execute(query,parameters):
                    item=dict(row)
                    item["features"]=json.loads(item.pop("features_json"))
                    result.append(item)
            return sorted(result,key=lambda r:(r["event_time"],r["event_id"]))
        finally:
            if own_transaction:
                self._db.rollback()  # End the read snapshot, never commit another caller's work.
