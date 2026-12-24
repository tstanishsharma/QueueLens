"""Transactional operational research protocols on the existing event log/queue."""
from datetime import datetime,timedelta,timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
from .queue import ReviewQueue,QueueFull
from .eventlog import EventConflict,_utc
from .config import ProtocolConfig
from .ledger import canonical,verify
from .allocation import allocate,derived_seed
from .censoring import fit,constant
from .delay_certificate import evaluate

SOURCES=('config.py','ledger.py','anytime.py','delay_certificate.py','allocation.py','censoring.py','engine.py','eventlog.py','queue.py','store.py')
def implementation():
    root=Path(__file__).parent
    return {n:sha256((root/n).read_bytes()).hexdigest() for n in SOURCES}

class ResearchEngine(ReviewQueue):
    def __init__(self,path='queuelens.sqlite3',*,clock=None):
        super().__init__(path,clock=clock)
        self._db.executescript('''
        CREATE TABLE IF NOT EXISTS ql_family(id INTEGER PRIMARY KEY CHECK(id=1),alpha REAL NOT NULL,budget INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS ql_protocols(protocol_id TEXT PRIMARY KEY,version_index INTEGER UNIQUE NOT NULL,config TEXT NOT NULL,created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS ql_cohorts(protocol_id TEXT NOT NULL,cohort_id TEXT NOT NULL,cohort_index INTEGER NOT NULL,
            model_version TEXT NOT NULL,admitted_at TEXT NOT NULL,budget INTEGER NOT NULL,seed TEXT NOT NULL,
            allocation TEXT NOT NULL,forecast TEXT NOT NULL,PRIMARY KEY(protocol_id,cohort_id),UNIQUE(protocol_id,cohort_index));
        CREATE TABLE IF NOT EXISTS ql_members(model_version TEXT NOT NULL,event_id TEXT NOT NULL,protocol_id TEXT NOT NULL,
            cohort_id TEXT NOT NULL,stratum TEXT NOT NULL,selected INTEGER NOT NULL,probability REAL,
            PRIMARY KEY(model_version,event_id));
        CREATE TABLE IF NOT EXISTS ql_looks(protocol_id TEXT NOT NULL,cohort_id TEXT NOT NULL,look_index INTEGER NOT NULL,
            ledger_seq INTEGER NOT NULL REFERENCES ql_ledger(seq),PRIMARY KEY(protocol_id,cohort_id,look_index));
        ''')
        for table in ('ql_family','ql_protocols','ql_cohorts','ql_members','ql_looks'):
            for op in ('UPDATE','DELETE'):
                self._db.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_{op.lower()} BEFORE {op} ON {table}
                    BEGIN SELECT RAISE(ABORT,'Research protocol records are append-only'); END""")
        self._db.commit()

    def _protocol(self,pid):
        row=self._db.execute('SELECT * FROM ql_protocols WHERE protocol_id=?',(pid,)).fetchone()
        if row is None:raise KeyError('Unknown research protocol')
        return row,json.loads(row['config'])

    def register(self,pid,configuration):
        if not isinstance(pid,str) or not pid or len(pid)>128:raise ValueError('Protocol ID required, at most 128 characters')
        cfg=ProtocolConfig.model_validate(configuration).model_dump(mode='json');encoded=canonical(cfg)
        with self._db:
            self._db.execute('BEGIN IMMEDIATE')
            old=self._db.execute('SELECT * FROM ql_protocols WHERE protocol_id=?',(pid,)).fetchone()
            if old:
                if old['config']!=encoded:raise EventConflict('Protocol configurations are immutable')
                return dict(protocol_id=pid,version_index=old['version_index'],created=False)
            family=self._db.execute('SELECT * FROM ql_family WHERE id=1').fetchone()
            if family and (family['alpha']!=cfg['alpha'] or family['budget']!=cfg['family_budget']):
                raise EventConflict('The database family alpha/budget ceiling cannot be reset by a new protocol')
            if family is None:self._db.execute('INSERT INTO ql_family VALUES (1,?,?)',(cfg['alpha'],cfg['family_budget']))
            index=self._db.execute('SELECT COALESCE(MAX(version_index),0)+1 FROM ql_protocols').fetchone()[0]
            now=_utc(self._now())
            self._db.execute('INSERT INTO ql_protocols VALUES (?,?,?,?)',(pid,index,encoded,now))
            self._append_event('protocol',pid,dict(config=cfg,version_index=index,implementation=implementation(),
                runtime=dict(python=platform.python_version(),platform=platform.platform())))
            return dict(protocol_id=pid,version_index=index,created=True)

    def _records(self,cutoff):
        records=[]
        for row in self._db.execute('''SELECT m.*,c.admitted_at FROM ql_members m JOIN ql_cohorts c
            ON c.protocol_id=m.protocol_id AND c.cohort_id=m.cohort_id WHERE m.selected=1'''):
            p=self._db.execute('SELECT probability FROM predictions WHERE model_version=? AND event_id=?',
                              (row['model_version'],row['event_id'])).fetchone()
            label=self._db.execute('''SELECT * FROM labels WHERE model_version=? AND event_id=? AND revision=1
                AND arrival_time<=? AND recorded_at<=?''',(row['model_version'],row['event_id'],cutoff,cutoff)).fetchone()
            start=datetime.fromisoformat(row['admitted_at']);end=datetime.fromisoformat(cutoff)
            if label:end=max(datetime.fromisoformat(label['arrival_time']),datetime.fromisoformat(label['recorded_at']))
            if end<start:raise ValueError('Label availability precedes actual review admission')
            records.append(dict(stratum=f"predicted_class={int(p[0]>=.5)}",duration=(end-start).total_seconds(),completed=label is not None,
                error=int((p[0]>=.5)!=label['label']) if label else None))
        return records

    def admit(self,pid,cid,version,event_ids,budget=None):
        ids=sorted(event_ids)
        if not isinstance(cid,str) or not cid or len(cid)>128 or not ids or len(ids)>10000 or len(ids)!=len(set(ids)):
            raise ValueError('Cohort requires a nonempty ID and 1..10000 distinct prediction IDs')
        with self._db:
            self._db.execute('BEGIN IMMEDIATE')
            protocol,cfg=self._protocol(pid)
            B=min(cfg['review_budget'],len(ids)) if budget is None else budget
            if type(B) is not int or not 0<=B<=min(len(ids),cfg['review_budget']):raise ValueError('Budget exceeds configured review limit or population')
            old=self._db.execute('SELECT * FROM ql_cohorts WHERE protocol_id=? AND cohort_id=?',(pid,cid)).fetchone()
            if old:
                members=[r[0] for r in self._db.execute('SELECT event_id FROM ql_members WHERE protocol_id=? AND cohort_id=? ORDER BY event_id',(pid,cid))]
                if members!=ids or old['model_version']!=version or old['budget']!=B:raise EventConflict('Cohort retry differs from frozen admission')
                return self.cohort(pid,cid)
            now=self._now();cutoff=_utc(now)
            self._reject_known_outcomes(version,ids)
            rows=self.replay(version,now,ids,include_features=False,knowledge_as_of=now)
            if len(rows)!=len(ids):raise ValueError('All predictions must already be available at admission')
            for i in ids:
                if self._db.execute('SELECT 1 FROM ql_members WHERE model_version=? AND event_id=?',(version,i)).fetchone():
                    raise EventConflict('Research cohorts cannot reuse a population member, even under a new protocol')
            spent=self._db.execute('SELECT COALESCE(SUM(budget),0) FROM ql_cohorts').fetchone()[0]
            if spent+B>cfg['family_budget']:raise QueueFull('Persistent family review budget exhausted')
            self._recover_expired_leases(cutoff)
            active=self._db.execute("SELECT COUNT(*) FROM review_jobs WHERE state IN ('ready','leased')").fetchone()[0]
            if active+B>self.capacity:raise QueueFull('Insufficient queue capacity; no draw/admission/budget was committed')
            if any(self._db.execute('SELECT 1 FROM review_jobs WHERE model_version=? AND event_id=?',(version,i)).fetchone() for i in ids):
                raise EventConflict('A population member already has a legacy review job')
            index=self._db.execute('SELECT COALESCE(MAX(cohort_index),0)+1 FROM ql_cohorts WHERE protocol_id=?',(pid,)).fetchone()[0]
            watermark=self._db.execute('SELECT COALESCE(MAX(seq),0) FROM ql_ledger').fetchone()[0]
            forecast=(fit(self._records(cutoff),step=cfg['look_seconds'],bins=cfg['forecast_bins']) if cfg['arrival_model_enabled'] else
                      constant(step=cfg['look_seconds'],bins=cfg['forecast_bins']))
            forecast.update(training_cutoff=cutoff,training_watermark=watermark)
            seed=derived_seed(cfg['seed'],pid,index)
            allocation=allocate(rows,B,cfg,forecast,version_index=protocol['version_index'],cohort_index=index,seed=seed)
            self._db.execute('INSERT INTO ql_cohorts VALUES (?,?,?,?,?,?,?,?,?)',
                (pid,cid,index,version,cutoff,B,str(seed),canonical(allocation),canonical(forecast)))
            deadline=_utc(now+timedelta(seconds=cfg['look_seconds']*cfg['forecast_bins']*2))
            for c in allocation['candidates']:
                self._db.execute('INSERT INTO ql_members VALUES (?,?,?,?,?,?,?)',
                    (version,c['event_id'],pid,cid,c['stratum'],int(c['selected']),c['probability']))
                if c['selected']:
                    self._db.execute('''INSERT INTO review_jobs(model_version,event_id,block_id,requested_at,deadline,priority,state,max_attempts)
                        VALUES (?,?,?,?,?,0,'ready',3)''',(version,c['event_id'],f'research/{pid}/{cid}',cutoff,deadline))
            self._append_event('admission',pid+'/'+cid,dict(protocol_id=pid,cohort_id=cid,model_version=version,
                cohort_index=index,admitted_at=cutoff,seed=seed,budget=B,allocation=allocation,forecast=forecast,
                information_watermark=watermark,predictions=rows,implementation=implementation()))
        return self.cohort(pid,cid)

    def cohort(self,pid,cid):
        row=self._db.execute('SELECT * FROM ql_cohorts WHERE protocol_id=? AND cohort_id=?',(pid,cid)).fetchone()
        if row is None:raise KeyError('Unknown research cohort')
        value=dict(row);value['allocation']=json.loads(value['allocation']);value['forecast']=json.loads(value['forecast'])
        return value

    def _history(self,pid,cid):
        result=[]
        for r in self._db.execute('''SELECT l.payload FROM ql_looks k JOIN ql_ledger l ON k.ledger_seq=l.seq
            WHERE k.protocol_id=? AND k.cohort_id=? ORDER BY k.look_index''',(pid,cid)):
            result.append(json.loads(r[0])['input']['history'][-1])
        return result

    def issue(self,pid,cid,index):
        if type(index) is not int or index<1:raise ValueError('Look index must be a positive integer')
        with self._db:
            self._db.execute('BEGIN IMMEDIATE')
            prior=self._db.execute('SELECT ledger_seq FROM ql_looks WHERE protocol_id=? AND cohort_id=? AND look_index=?',(pid,cid,index)).fetchone()
            if prior:return self._decision(prior[0])
            protocol,cfg=self._protocol(pid);cohort=self.cohort(pid,cid)
            if not cfg['anytime_enabled'] and index!=cfg['single_look_index']:
                raise ValueError('Anytime off: only the precommitted single look may issue a certificate')
            history=self._history(pid,cid)
            if history and index<=history[-1]['index']:raise ValueError('Cannot insert a look before an already issued look')
            try:due=datetime.fromisoformat(cohort['admitted_at'])+timedelta(seconds=index*cfg['look_seconds'])
            except OverflowError as error:raise ValueError('Look timestamp exceeds supported datetime range') from error
            if due>self._now():raise ValueError('This deterministic look is not due yet')
            rows=self.replay(cohort['model_version'],due,[c['event_id'] for c in cohort['allocation']['candidates']],False,knowledge_as_of=due)
            if len(rows)!=len(cohort['allocation']['candidates']):raise ValueError('Population unavailable at issued cutoff')
            lookup={r['event_id']:r for r in rows};counts={h:[0,0] for h in cohort['allocation']['groups']}
            revised=bool(self._db.execute("""SELECT 1 FROM labels l JOIN ql_members m
                ON m.model_version=l.model_version AND m.event_id=l.event_id
                WHERE m.protocol_id=? AND m.cohort_id=? AND l.revision>1 AND l.recorded_at<=? LIMIT 1""",
                (pid,cid,_utc(due))).fetchone())
            for c in cohort['allocation']['candidates']:
                if not c['selected']:continue
                r=lookup[c['event_id']]
                if r['label'] is not None:counts[c['stratum']][int((r['probability']>=.5)==r['label'])]+=1
            history.append(dict(index=index,age_seconds=index*cfg['look_seconds'],as_of=_utc(due),counts=counts))
            watermark=self._db.execute('SELECT COALESCE(MAX(seq),0) FROM ql_ledger').fetchone()[0]
            snapshot=dict(config=cfg,version_index=protocol['version_index'],cohort_index=cohort['cohort_index'],
                          groups=cohort['allocation']['groups'],history=history,revised=revised)
            result=self._evaluate(snapshot)
            payload=dict(protocol_id=pid,cohort_id=cid,look_index=index,as_of=_utc(due),issued_at=_utc(self._now()),
                knowledge_watermark=watermark,input=snapshot,input_sha256=sha256(canonical(snapshot).encode()).hexdigest(),
                source_hashes=implementation(),result=result,observed_inputs=rows)
            seq=self._append_event('decision',f'{pid}/{cid}/{index}',payload)
            self._db.execute('INSERT INTO ql_looks VALUES (?,?,?,?)',(pid,cid,index,seq))
        return self._decision(seq)

    @staticmethod
    def _evaluate(snapshot):
        if snapshot.get('revised'):
            return dict(status='suspended_revision',lower=0.,upper=1.,pending=None,raw_model_conditional_estimate=None,
                reason='A corrected label changes the fixed-loss target; this cohort cannot issue a certified decision',
                assumption='Accurate immutable adjudicated labels required',frontier=None)
        return evaluate(snapshot)

    def _decision(self,seq):
        row=self._db.execute('SELECT * FROM ql_ledger WHERE seq=? AND kind=?',(seq,'decision')).fetchone()
        if row is None:raise KeyError('Unknown decision sequence')
        data=json.loads(row['payload'])
        return dict(sequence=seq,protocol_id=data['protocol_id'],cohort_id=data['cohort_id'],look_index=data['look_index'],
                    as_of=data['as_of'],issued_at=data['issued_at'],knowledge_watermark=data['knowledge_watermark'],
                    input_sha256=data['input_sha256'],result=data['result'])

    def replay_decision(self,seq):
        integrity=verify(self._db)
        row=self._db.execute('SELECT payload FROM ql_ledger WHERE seq=? AND kind=?',(seq,'decision')).fetchone()
        if row is None:raise KeyError('Unknown decision sequence')
        data=json.loads(row[0])
        if data['source_hashes']!=implementation():raise EventConflict('Implementation hashes changed; replay with the archived source version')
        if sha256(canonical(data['input']).encode()).hexdigest()!=data['input_sha256']:raise ValueError('Decision input digest mismatch')
        if canonical(self._evaluate(data['input']))!=canonical(data['result']):raise ValueError('Replayed calculation differs from saved decision')
        return dict(reproduced=True,decision=self._decision(seq),integrity=integrity)

    def status_protocol(self,pid):
        protocol,cfg=self._protocol(pid);cohorts=[]
        for r in self._db.execute('SELECT * FROM ql_cohorts WHERE protocol_id=? ORDER BY cohort_index',(pid,)):
            latest=self._db.execute('SELECT ledger_seq FROM ql_looks WHERE protocol_id=? AND cohort_id=? ORDER BY look_index DESC LIMIT 1',(pid,r['cohort_id'])).fetchone()
            value=dict(cohort_id=r['cohort_id'],model_version=r['model_version'],admitted_at=r['admitted_at'],budget=r['budget'],
                       latest=self._decision(latest[0]) if latest else None)
            # A known correction invalidates current use immediately, even between grid looks.
            corrected=self._db.execute('''SELECT 1 FROM labels l JOIN ql_members m ON l.model_version=m.model_version AND l.event_id=m.event_id
                WHERE m.protocol_id=? AND m.cohort_id=? AND l.revision>1 AND l.recorded_at<=? LIMIT 1''',
                (pid,r['cohort_id'],_utc(self._now()))).fetchone()
            value['current_use_suspended']=bool(corrected)
            cohorts.append(value)
        spent=self._db.execute('SELECT COALESCE(SUM(budget),0) FROM ql_cohorts').fetchone()[0]
        return dict(protocol_id=pid,version_index=protocol['version_index'],config=cfg,cohorts=cohorts,
                    family_spent=spent,family_remaining=cfg['family_budget']-spent,
                    scope='Sealed cohorts at issued grid cutoffs; no claim about future/open predictions')

    def run_due(self):
        outcomes=[];now=self._now()
        for r in self._db.execute('SELECT * FROM ql_cohorts').fetchall():
            _,cfg=self._protocol(r['protocol_id'])
            index=int((now-datetime.fromisoformat(r['admitted_at'])).total_seconds()//cfg['look_seconds'])
            if not cfg['anytime_enabled']:index=min(index,cfg['single_look_index'])
            if index<1 or (not cfg['anytime_enabled'] and index<cfg['single_look_index']):continue
            old=self._db.execute('SELECT MAX(look_index) FROM ql_looks WHERE protocol_id=? AND cohort_id=?',(r['protocol_id'],r['cohort_id'])).fetchone()[0]
            if old is None or index>old:
                try:outcomes.append(self.issue(r['protocol_id'],r['cohort_id'],index))
                except (ValueError,KeyError) as error:
                    with self._db:
                        self._append_event('research_check_failure',r['protocol_id']+'/'+r['cohort_id'],
                            dict(look_index=index,error=str(error),retryable=True))
        return outcomes
