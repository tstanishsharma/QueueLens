"""Read-only presentation adapter. Never issues, changes or combines certificates."""
import json
from .engine import ResearchEngine
from .eventlog import _utc


def dashboard_snapshot(engine:ResearchEngine,protocol_id=None):
    if not protocol_id:
        row=engine._db.execute('SELECT protocol_id FROM ql_protocols ORDER BY version_index DESC LIMIT 1').fetchone()
        protocol_id=row[0] if row else None
    protocol,cfg=engine._protocol(protocol_id) if protocol_id else (None,None)
    now=_utc(engine._now());cohorts=[];members={}
    if protocol:
        statuses={c['cohort_id']:c for c in engine.status_protocol(protocol_id)['cohorts']}
        saved=engine._db.execute('SELECT * FROM ql_cohorts WHERE protocol_id=? ORDER BY cohort_index DESC LIMIT 500',(protocol_id,)).fetchall()
        for row in saved:
            allocation=json.loads(row['allocation']);state=statuses[row['cohort_id']];last=state['latest'];result=last['result'] if last else {}
            suspended=state['current_use_suspended']
            pending=result.get('pending')
            if pending is None:pending=row['budget']
            status='suspended_revision' if suspended else result.get('status','no_certificate')
            if status not in ('within_limit','alert','insufficient_evidence','assumption_conflict','suspended_revision'):status='no_certificate'
            public_id=protocol_id+'/'+row['cohort_id']
            for c in allocation['candidates']:members[(row['model_version'],c['event_id'])]=public_id
            cohorts.append(dict(id=public_id,name=row['cohort_id'],model=row['model_version'],protocolId=protocol_id,
                admittedAt=row['admitted_at'],asOf=last['as_of'] if last else None,
                population=sum(g['population'] for g in allocation['groups'].values()),requested=row['budget'],
                pending=pending,reviewed=max(0,row['budget']-pending),status=status,
                lower=0 if suspended else result.get('lower',0),upper=1 if suspended else result.get('upper',1),
                estimate=None if suspended else result.get('raw_model_conditional_estimate'),threshold=cfg['threshold'],
                assumption=result.get('assumption','No issued certificate. Completion data has not been assessed at an authorized look.'),
                reason='A corrected label suspends current use of this cohort.' if suspended else result.get('reason','Waiting for the first authorized look.'),
                gamma=result.get('gamma'),sequence=last['sequence'] if last else None,policy=allocation['search']))
    activity=[]
    allowed_ids={c['id'] for c in cohorts}
    for row in engine._db.execute('SELECT * FROM ql_ledger ORDER BY seq DESC LIMIT 500'):
        p=json.loads(row['payload']);kind=row['kind'];cid=None
        if p.get('protocol_id') and p.get('cohort_id'):cid=p['protocol_id']+'/'+p['cohort_id']
        if kind in ('label','queue_claim','queue_failure','queue_completion','queue_recovery'):
            cid=members.get((p.get('model_version'),p.get('event_id')))
            # Queue transitions use a reference key rather than repeat its identity.
            if cid is None and '/' in row['event_key']:
                v,i=row['event_key'].split('/',1);cid=members.get((v,i))
        if protocol_id and p.get('protocol_id')!=protocol_id and cid not in allowed_ids and not (kind=='protocol' and row['event_key']==protocol_id):continue
        entry=None
        if kind=='decision':
            status=p['result']['status'];title='Threshold exceeded' if status=='alert' else 'Cohort within limit' if status=='within_limit' else 'Evidence assessment saved'
            entry=dict(kind='decision',title=title,description=f"{p['cohort_id']} · look {p['look_index']} · {status.replace('_',' ')}",attention=status in ('alert','assumption_conflict','suspended_revision'))
        elif kind=='admission':entry=dict(kind='review',title='Review budget reserved',description=f"{p['cohort_id']} · {p['budget']} selected reviews")
        elif kind=='label':entry=dict(kind='feedback',title='Label recorded',description=f"{p['event_id']} · revision {p['revision']}")
        elif kind=='protocol':entry=dict(kind='protocol',title='Protocol registered',description=f"{row['event_key']} · immutable version {p['version_index']}")
        elif kind=='queue_completion':entry=dict(kind='review',title='Review completed',description=row['event_key'])
        if entry:
            activity.append(dict(id=str(row['seq']),at=row['recorded_at'],cohortId=cid,**entry))
            if len(activity)==100:break
    family=engine._db.execute('SELECT alpha,budget FROM ql_family WHERE id=1').fetchone()
    spent=engine._db.execute('SELECT COALESCE(SUM(budget),0) FROM ql_cohorts').fetchone()[0]
    return dict(source='live',anchor=now[:10],updatedAt=now,cohorts=cohorts,activity=activity,protocolId=protocol_id,
        familyBudget=family['budget'] if family else 0,familySpent=spent,
        scope='Most recent 500 cohorts and 100 activity records; counts reflect latest issued looks. No new statistical decisions are made by this view.')
