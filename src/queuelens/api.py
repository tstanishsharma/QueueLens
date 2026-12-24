"""Local QueueLens API. Run with uvicorn queuelens.api:app --host 127.0.0.1."""
from dataclasses import asdict
from datetime import datetime
import os
import hmac
import json
import csv
from io import StringIO
from pathlib import Path
from fastapi.responses import FileResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.gzip import GZipMiddleware
from .dashboard import dashboard_snapshot
from typing import Any, Literal
from fastapi import FastAPI, HTTPException, Query, Response, Body, Request
from pydantic import BaseModel, Field, AwareDatetime, ConfigDict, StrictInt
from .eventlog import PredictionEvent, LabelEvent, EventConflict
from .store import AuditStore
from .decision import decide
from .risk import estimate_risk
from .rolling import decide_window
from .schedule import MonitorStore
from .signals import change_signals
from .queue import ReviewQueue,QueueFull
from .diagnostics import diagnose
from .http_limits import BodyLimitMiddleware
from .config import ProtocolConfig
from .engine import ResearchEngine
from .aggregate import AggregateStore

class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

class PredictionInput(Input):
    model_version: str = Field(min_length=1)
    event_id: str = Field(min_length=1)
    event_time: AwareDatetime
    probability: float = Field(ge=0,le=1)
    features: dict[str, Any] = Field(default_factory=dict)

class PredictionBatch(Input):
    predictions: list[PredictionInput] = Field(min_length=1,max_length=10000)

class LabelInput(Input):
    model_version: str = Field(min_length=1)
    event_id: str = Field(min_length=1)
    arrival_time: AwareDatetime
    label: StrictInt = Field(ge=0,le=1)
    revision: StrictInt = Field(default=1,ge=1)

class LabelBatch(Input):
    labels: list[LabelInput] = Field(min_length=1,max_length=10000)

class BlockInput(Input):
    model_version: str = Field(min_length=1)
    block_id: str = Field(min_length=1)
    event_ids: list[str] = Field(min_length=1,max_length=10000)
    request_time: AwareDatetime
    budget: StrictInt = Field(ge=1)
    policy: Literal["uniform","balanced_prediction","adaptive"] = "uniform"
    horizon_seconds: StrictInt = Field(default=100,ge=1)
    history_weight: float = Field(default=1.0,ge=0,le=1)
    seed: StrictInt = 0

class WindowInput(Input):
    model_version: str = Field(min_length=1)
    block_ids: list[str] = Field(min_length=1, max_length=100)
    as_of: AwareDatetime
    threshold: float = Field(default=.3, ge=0, le=1)
    alpha: float = Field(default=.05, gt=0, lt=1)
    bound: Literal["hoeffding", "kl"] = "hoeffding"
    knowledge_as_of: AwareDatetime | None = None

class ScheduledCheck(Input):
    as_of: AwareDatetime
    block_ids: list[str] = Field(min_length=1,max_length=100)

class PlanInput(Input):
    plan_id: str = Field(min_length=1)
    model_version: str = Field(min_length=1)
    checks: list[ScheduledCheck] = Field(min_length=1, max_length=1000)
    threshold: float = Field(default=.3,ge=0,le=1)
    alpha: float = Field(default=.05,gt=0,lt=1)
    bound: Literal["hoeffding","kl"] = "hoeffding"

class ResearchProtocolInput(Input):
    protocol_id: str = Field(min_length=1,max_length=128)
    config: ProtocolConfig = Field(default_factory=ProtocolConfig)

class CohortReference(Input):
    protocol_id: str = Field(min_length=1,max_length=128)
    cohort_id: str = Field(min_length=1,max_length=128)

class AggregateInput(Input):
    cohorts: list[CohortReference] = Field(default_factory=list,max_length=100)
    threshold: float = Field(default=.3,ge=0,le=1)

class ResearchAdmissionInput(Input):
    cohort_id: str = Field(min_length=1,max_length=128)
    model_version: str = Field(min_length=1)
    event_ids: list[str] = Field(min_length=1,max_length=10000)
    budget: StrictInt | None = Field(default=None,ge=0,le=1000)

class QueueBatchInput(Input):
    model_version: str = Field(min_length=1)
    block_id: str = Field(min_length=1)
    deadline: AwareDatetime
    priority: StrictInt = Field(default=0,ge=-2147483648,le=2147483647)
    max_attempts: StrictInt = Field(default=3,ge=1,le=100)

class ClaimInput(Input):
    worker: str = Field(min_length=1)
    lease_seconds: StrictInt = Field(default=30,ge=1,le=3600)

class LeaseInput(Input):
    model_version: str = Field(min_length=1)
    event_id: str = Field(min_length=1)
    token: str = Field(min_length=1)

class CompletionInput(LeaseInput):
    label: StrictInt = Field(ge=0,le=1)

class FailureInput(LeaseInput):
    message: str = Field(min_length=1,max_length=512)

def create_app(database=None,api_token=None):
    database = database or os.environ.get("QUEUELENS_DB","queuelens.sqlite3")
    application = FastAPI(title="QueueLens", version="0.4.0")
    application.add_middleware(GZipMiddleware,minimum_size=1000)
    application.add_middleware(BodyLimitMiddleware)
    expected_token = os.environ.get("QUEUELENS_API_TOKEN","") if api_token is None else api_token

    @application.middleware("http")
    async def token_access(request: Request,call_next):
        if expected_token and request.url.path.startswith("/v1/"):
            supplied = request.headers.get("Authorization","")
            if not hmac.compare_digest(supplied.encode(),("Bearer "+expected_token).encode()):
                return JSONResponse(status_code=401,content={"detail":"A valid API token is required"})
        return await call_next(request)


    def read_window(store,version,block_ids,as_of,knowledge_as_of=None):
        size=0
        for block_id in block_ids:
            saved=store._db.execute("SELECT specification FROM audit_blocks WHERE model_version=? AND block_id=?",
                                    (version,block_id)).fetchone()
            if saved is None:
                raise KeyError("Unknown audit block")
            size+=len(json.loads(saved[0])[0])
        if size>10000:
            raise ValueError("A window may contain at most 10000 predictions")
        return [store.replay_block(version,b,as_of,include_features=False,knowledge_as_of=knowledge_as_of) for b in block_ids]

    def failure(error):
        code = 429 if isinstance(error,QueueFull) else 409 if isinstance(error,EventConflict) else 404 if isinstance(error,KeyError) else 422
        raise HTTPException(status_code=code,detail=str(error))

    bundle=Path(__file__).parent / 'web' / 'dashboard'
    if bundle.exists():application.mount('/dashboard',StaticFiles(directory=bundle,html=True),name='dashboard-assets')

    @application.get('/tools',include_in_schema=False)
    def operational_tools():
        return FileResponse(Path(__file__).parent / 'web' / 'index.html')

    @application.get('/v1/dashboard')
    def overview(protocol_id:str|None=None):
        try:
            with ResearchEngine(database) as engine:return dashboard_snapshot(engine,protocol_id)
        except (ValueError,KeyError) as error:failure(error)

    @application.get("/", include_in_schema=False)
    def dashboard():
        return FileResponse(bundle / "index.html" if (bundle / "index.html").exists() else Path(__file__).parent / "web" / "index.html")

    @application.get("/health")
    def health():
        with AuditStore(database) as store:
            store._db.execute("SELECT 1")
        return {"status":"ok"}

    @application.post("/v1/predictions")
    def prediction(body: PredictionInput, response: Response):
        try:
            with AuditStore(database) as store:
                created = store.record_prediction(PredictionEvent(**body.model_dump()))
            response.status_code = 201 if created else 200
            return {"created":created}
        except (ValueError, KeyError) as error:
            failure(error)

    @application.post("/v1/predictions/batch")
    def prediction_batch(body: PredictionBatch):
        try:
            events = [PredictionEvent(**item.model_dump()) for item in body.predictions]
            with AuditStore(database) as store:
                created = store.record_predictions(events)
            return {"received":len(events),"created":sum(created),"reused":len(events)-sum(created)}
        except (ValueError,KeyError) as error:
            failure(error)

    @application.post("/v1/predictions/csv")
    def import_csv(content: str = Body(media_type="text/csv",max_length=5000000)):
        try:
            if len(content.encode("utf-8"))>5000000:
                raise ValueError("CSV exceeds 5 MB")
            reader = csv.DictReader(StringIO(content.lstrip("\ufeff")),strict=True)
            required = {"model_version","event_id","event_time","probability"}
            fields = reader.fieldnames or []
            if len(fields)!=len(set(fields)) or not required.issubset(fields):
                raise ValueError("CSV requires unique headers model_version,event_id,event_time,probability")
            if set(fields)-required-{"features"}:
                raise ValueError("Unknown CSV columns")
            events = []
            for index, row in enumerate(reader,2):
                if len(events)>=10000:
                    raise ValueError("CSV exceeds 10000 predictions")
                if None in row or any(value is None for value in row.values()):
                    raise ValueError(f"CSV row {index} has the wrong number of fields")
                if "features" in row:
                    row["features"] = json.loads(row["features"]) if row["features"] else {}
                item = PredictionInput.model_validate(row)
                events.append(PredictionEvent(**item.model_dump()))
            if not events:
                raise ValueError("CSV has no prediction rows")
            with AuditStore(database) as store:
                created = store.record_predictions(events)
            return {"received":len(events),"created":sum(created),"reused":len(events)-sum(created)}
        except (ValueError,KeyError,csv.Error) as error:
            failure(error)

    @application.post("/v1/labels")
    def label(body: LabelInput, response: Response):
        try:
            with AuditStore(database) as store:
                created = store.record_label(LabelEvent(**body.model_dump()))
            response.status_code = 201 if created else 200
            return {"created":created}
        except (ValueError, KeyError) as error:
            failure(error)

    @application.post("/v1/labels/batch")
    def label_batch(body: LabelBatch):
        try:
            with AuditStore(database) as store:
                created = store.record_labels([LabelEvent(**item.model_dump()) for item in body.labels])
            return {"received":len(created),"created":sum(created),"reused":len(created)-sum(created)}
        except (ValueError,KeyError) as error:
            failure(error)

    @application.post("/v1/labels/csv")
    def labels_csv(content: str = Body(media_type="text/csv",max_length=5000000)):
        try:
            if len(content.encode("utf-8"))>5000000:
                raise ValueError("CSV exceeds 5 MB")
            reader = csv.DictReader(StringIO(content.lstrip("\ufeff")),strict=True)
            required = {"model_version","event_id","arrival_time","label"}
            fields = reader.fieldnames or []
            if len(fields)!=len(set(fields)) or not required.issubset(fields):
                raise ValueError("CSV requires unique headers model_version,event_id,arrival_time,label")
            if set(fields)-required-{"revision"}:
                raise ValueError("Unknown label CSV columns")
            events = []
            for index,row in enumerate(reader,2):
                if len(events)>=10000:
                    raise ValueError("CSV exceeds 10000 labels")
                if None in row or any(value is None for value in row.values()):
                    raise ValueError(f"CSV row {index} has the wrong number of fields")
                row["label"] = int(row["label"])
                row["revision"] = int(row.get("revision") or 1)
                events.append(LabelEvent(**LabelInput.model_validate(row).model_dump()))
            if not events:
                raise ValueError("CSV has no labels")
            with AuditStore(database) as store:
                created = store.record_labels(events)
            return {"received":len(events),"created":sum(created),"reused":len(events)-sum(created)}
        except (ValueError,KeyError,csv.Error) as error:
            failure(error)

    @application.post("/v1/blocks")
    def block(body: BlockInput):
        try:
            with AuditStore(database) as store:
                if body.policy == "adaptive":
                    draw = store.create_adaptive_block(body.model_version,body.block_id,
                        body.event_ids,body.request_time,body.budget,body.seed,body.horizon_seconds,body.history_weight)
                else:
                    draw = store.create_block(body.model_version,body.block_id,body.event_ids,
                        body.request_time,body.budget,body.policy,body.seed)
            return {"selections":[asdict(item) for item in draw]}
        except (ValueError, KeyError) as error:
            failure(error)

    @application.get("/v1/blocks/{model_version}/{block_id}/decision")
    def decision(model_version: str, block_id: str, as_of: AwareDatetime,
                 knowledge_as_of: AwareDatetime | None = None,
                 threshold: float = Query(default=.3,ge=0,le=1),
                 alpha: float = Query(default=.05,gt=0,lt=1)):
        try:
            with AuditStore(database) as store:
                rows, audits = store.replay_block(model_version,block_id,as_of,include_features=False,knowledge_as_of=knowledge_as_of)
            return {"review_count":len(audits), "risk":asdict(estimate_risk(rows,audits)),
                    "decision":asdict(decide(rows,audits,threshold=threshold,alpha=alpha)),
                    "replay_mode":"as_known" if knowledge_as_of else "retrospective_event_time",
                    "validity_scope":"Fixed population and random draw with immutable binary outcomes; new windows/plans require separate multiplicity control"}
        except (ValueError, KeyError) as error:
            failure(error)
    @application.post("/v1/windows/decision")
    def window(body: WindowInput):
        try:
            if len(set(body.block_ids)) != len(body.block_ids):
                raise ValueError("Choose distinct block IDs")
            with AuditStore(database) as store:
                blocks = read_window(store,body.model_version,body.block_ids,body.as_of,body.knowledge_as_of)
            ids = [row["event_id"] for rows, _ in blocks for row in rows]
            if len(ids) != len(set(ids)):
                raise ValueError("Window blocks must have disjoint prediction membership")
            decision = decide_window(blocks, threshold=body.threshold,
                                     alpha=body.alpha, bound=body.bound)
            return {"decision":asdict(decision),
                    "replay_mode":"as_known" if body.knowledge_as_of else "retrospective_event_time",
                    "validity_scope":"One fixed window; repeated new window selection is not jointly controlled",
                    "review_count":sum(len(audits) for _, audits in blocks),
                    "risk":{"pending":sum(estimate_risk(rows,audits).pending
                                         for rows,audits in blocks)}}
        except (ValueError, KeyError) as error:
            failure(error)
    @application.get("/v1/blocks/{model_version}/{block_id}/design")
    def design(model_version: str, block_id: str):
        try:
            with AuditStore(database) as store:
                row = store._db.execute("SELECT * FROM audit_blocks WHERE model_version=? AND block_id=?",
                                        (model_version,block_id)).fetchone()
                if row is None:
                    raise KeyError("Unknown audit block")
                spec = json.loads(row["specification"])
                history = None
                exists = store._db.execute("SELECT 1 FROM sqlite_master WHERE name='adaptive_history'").fetchone()
                if exists:
                    snapshot = store._db.execute("SELECT snapshot FROM adaptive_history WHERE model_version=? AND block_id=?",
                                                 (model_version,block_id)).fetchone()
                    if snapshot:
                        history = json.loads(snapshot[0])
            return dict(policy=spec[2],population=len(spec[0]),budget=spec[1],seed=spec[3],
                        history_weight=spec[5] if len(spec)>5 else 1.,history=history)
        except (ValueError,KeyError) as error:
            failure(error)

    @application.post("/v1/plans")
    def register(body: PlanInput):
        try:
            with MonitorStore(database) as store:
                return store.register_plan(body.plan_id,body.model_version,
                    [check.model_dump(mode="json") for check in body.checks],
                    body.threshold,body.alpha,body.bound)
        except (ValueError,KeyError) as error:
            failure(error)

    @application.post("/v1/plans/{plan_id}/checks/{index}")
    def execute_check(plan_id: str, index: int):
        try:
            with MonitorStore(database) as store:
                return store.run_check(plan_id,index)
        except (ValueError,KeyError) as error:
            failure(error)
    @application.get("/v1/plans/{plan_id}")
    def plan_status(plan_id: str):
        try:
            with MonitorStore(database) as store:
                return store.plan_status(plan_id)
        except (ValueError,KeyError) as error:
            failure(error)

    @application.get("/v1/plans/{plan_id}/report")
    def report(plan_id: str):
        try:
            with MonitorStore(database) as store:
                status = store.plan_status(plan_id)
                spec = json.loads(store._db.execute(
                    "SELECT specification FROM monitor_plans WHERE plan_id=?",
                    (plan_id,)).fetchone()[0])
            payload = dict(report_schema=1,plan=status,configuration=spec)
            return Response(content=json.dumps(payload,indent=2,allow_nan=False),
                            media_type="application/json",
                            headers={"Content-Disposition":'attachment; filename="queuelens-monitor-report.json"'})
        except (ValueError,KeyError) as error:
            failure(error)

    @application.post("/v1/windows/change-signals")
    def signals(body: WindowInput):
        try:
            if len(body.block_ids) != len(set(body.block_ids)):
                raise ValueError("Choose distinct block IDs")
            with AuditStore(database) as store:
                blocks = read_window(store,body.model_version,body.block_ids,body.as_of,body.knowledge_as_of)
            return change_signals(blocks)
        except ImportError:
            raise HTTPException(status_code=503,detail="Install QueueLens with its ml extra to enable ADWIN.")
        except (ValueError,KeyError) as error:
            failure(error)

    @application.get("/v1/reviews/status")
    def reviews_status():
        with ReviewQueue(database) as queue:
            return queue.status()

    @application.post("/v1/reviews/enqueue")
    def reviews_enqueue(body: QueueBatchInput):
        try:
            with ReviewQueue(database) as queue:
                return queue.enqueue(body.model_version,body.block_id,body.deadline,
                                     body.priority,body.max_attempts)
        except (ValueError,KeyError) as error:
            failure(error)

    @application.post("/v1/reviews/claim")
    def reviews_claim(body: ClaimInput):
        try:
            with ReviewQueue(database) as queue:
                return {"job":queue.claim(body.worker,body.lease_seconds)}
        except (ValueError,KeyError) as error:
            failure(error)

    @application.post("/v1/reviews/complete")
    def reviews_complete(body: CompletionInput):
        try:
            with ReviewQueue(database) as queue:
                return queue.complete(body.model_version,body.event_id,body.token,body.label)
        except (ValueError,KeyError) as error:
            failure(error)

    @application.post("/v1/reviews/fail")
    def reviews_fail(body: FailureInput):
        try:
            with ReviewQueue(database) as queue:
                return queue.fail(body.model_version,body.event_id,body.token,body.message)
        except (ValueError,KeyError) as error:
            failure(error)

    @application.post("/v1/windows/diagnostics")
    def diagnostics(body: WindowInput):
        try:
            if len(set(body.block_ids))!=len(body.block_ids):
                raise ValueError("Choose distinct batch IDs")
            with AuditStore(database) as store:
                blocks=read_window(store,body.model_version,body.block_ids,body.as_of,body.knowledge_as_of)
            return diagnose(blocks,body.threshold,body.alpha)
        except (ValueError,KeyError) as error:
            failure(error)

    @application.post('/v1/research/protocols')
    def research_register(body: ResearchProtocolInput):
        try:
            with ResearchEngine(database) as engine:
                return engine.register(body.protocol_id,body.config.model_dump(mode='json'))
        except (ValueError,KeyError) as error:failure(error)

    @application.post('/v1/research/protocols/{pid}/cohorts')
    def research_admit(pid:str,body:ResearchAdmissionInput):
        try:
            with ResearchEngine(database) as engine:
                return engine.admit(pid,body.cohort_id,body.model_version,body.event_ids,body.budget)
        except (ValueError,KeyError) as error:failure(error)

    @application.post('/v1/research/protocols/{pid}/cohorts/{cid}/looks/{index}')
    def research_look(pid:str,cid:str,index:int):
        try:
            with ResearchEngine(database) as engine:return engine.issue(pid,cid,index)
        except (ValueError,KeyError) as error:failure(error)

    @application.get('/v1/research/protocols/{pid}')
    def research_status(pid:str):
        try:
            with ResearchEngine(database) as engine:return engine.status_protocol(pid)
        except (ValueError,KeyError) as error:failure(error)

    @application.get('/v1/research/decisions/{seq}/replay')
    def research_replay(seq:int):
        try:
            with AggregateStore(database) as engine:
                kind=engine._db.execute('SELECT kind FROM ql_ledger WHERE seq=?',(seq,)).fetchone()
                return engine.replay_aggregate(seq) if kind and kind[0]=='aggregate_decision' else engine.replay_decision(seq)
        except (ValueError,KeyError) as error:failure(error)

    @application.post('/v1/research/windows')
    def research_aggregate(body:AggregateInput):
        try:
            with AggregateStore(database) as engine:
                return engine.issue_aggregate([r.model_dump() for r in body.cohorts],body.threshold)
        except (ValueError,KeyError) as error:failure(error)

    return application

app = create_app()
