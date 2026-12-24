"""Simultaneous sealed-cohort aggregation, including data-chosen cohort unions."""
from hashlib import sha256
import json,math
from pathlib import Path
from .engine import ResearchEngine,implementation
from .eventlog import EventConflict,_utc
from .ledger import canonical,verify
from .delay_certificate import decision

def aggregate_result(snapshot):
    target=snapshot['members'];total=sum(m['population'] for m in target)
    if not total:return dict(status='empty_window',lower=0.,upper=1.,population=0,
                             reason='No target population; no risk or coverage claim',target_defined=False)
    lower=sum(m['population']/total*m['lower'] for m in target)
    upper=sum(m['population']/total*m['upper'] for m in target)
    # Convex-combination rounding must not exclude the exact weighted endpoints.
    if lower not in (0.,1.):lower=math.nextafter(lower,-math.inf)
    if upper not in (0.,1.):upper=math.nextafter(upper,math.inf)
    return dict(status=decision(lower,upper,snapshot['threshold']),lower=max(0.,lower),upper=min(1.,upper),
        population=total,target_defined=True,contains_suspended_cohort=any(m['suspended'] for m in target),
        reason='Population-weighted union of simultaneous cohort intervals; pending first looks and suspended cohorts use [0,1]')

def sources():return dict(implementation(),**{'aggregate.py':sha256(Path(__file__).read_bytes()).hexdigest()})

class AggregateStore(ResearchEngine):
    def issue_aggregate(self,references,threshold=.3):
        if not math.isfinite(threshold) or not 0<=threshold<=1 or len(references)>100:raise ValueError('Invalid aggregate request')
        keys=[(r['protocol_id'],r['cohort_id']) for r in references]
        if len(keys)!=len(set(keys)):raise ValueError('Duplicate cohort in union')
        with self._db:
            self._db.execute('BEGIN IMMEDIATE');members=[]
            for pid,cid in keys:
                cohort=self.cohort(pid,cid)
                status=self.status_protocol(pid)
                current=next(c for c in status['cohorts'] if c['cohort_id']==cid)
                last=current['latest'];suspended=current['current_use_suspended']
                interval=last['result'] if last and not suspended else dict(lower=0.,upper=1.)
                members.append(dict(protocol_id=pid,cohort_id=cid,population=sum(g['population'] for g in cohort['allocation']['groups'].values()),
                    lower=interval['lower'],upper=interval['upper'],suspended=suspended,
                    source_sequence=last['sequence'] if last else None))
            snapshot=dict(members=members,threshold=threshold)
            value=aggregate_result(snapshot)
            seq=self._append_event('aggregate_decision','sealed-cohort-union',dict(input=snapshot,result=value,source_hashes=sources()))
        return dict(sequence=seq,result=value)

    def replay_aggregate(self,seq):
        integrity=verify(self._db)
        row=self._db.execute("SELECT payload FROM ql_ledger WHERE seq=? AND kind='aggregate_decision'",(seq,)).fetchone()
        if row is None:raise KeyError('Unknown aggregate decision')
        p=json.loads(row[0])
        if p['source_hashes']!=sources():raise EventConflict('Replay requires the archived aggregate implementation')
        if canonical(p['result'])!=canonical(aggregate_result(p['input'])):raise ValueError('Aggregate replay differs')
        return dict(reproduced=True,decision=dict(sequence=seq,result=p['result']),integrity=integrity)
