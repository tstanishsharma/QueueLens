"""Sequenced immutable records and integrity checks for reproducible decisions."""
import hashlib
import json

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)

def install(db):
    db.executescript('''CREATE TABLE IF NOT EXISTS ql_ledger (
        seq INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT NOT NULL,event_key TEXT NOT NULL,
        recorded_at TEXT NOT NULL,payload TEXT NOT NULL,previous_hash TEXT NOT NULL,digest TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS ql_ledger_no_update BEFORE UPDATE ON ql_ledger
        BEGIN SELECT RAISE(ABORT,'Ledger is append-only'); END;
        CREATE TRIGGER IF NOT EXISTS ql_ledger_no_delete BEFORE DELETE ON ql_ledger
        BEGIN SELECT RAISE(ABORT,'Ledger is append-only'); END;''')

def append(db,kind,key,payload,recorded_at):
    previous=db.execute('SELECT digest,recorded_at FROM ql_ledger ORDER BY seq DESC LIMIT 1').fetchone()
    if previous and recorded_at<previous['recorded_at']:
        raise ValueError('Server clock moved backwards; ingestion is suspended to preserve time order')
    prev=previous[0] if previous else '0'*64
    encoded=canonical(payload)
    digest=hashlib.sha256(canonical([prev,kind,key,recorded_at,encoded]).encode()).hexdigest()
    cursor=db.execute('INSERT INTO ql_ledger(kind,event_key,recorded_at,payload,previous_hash,digest) VALUES (?,?,?,?,?,?)',
                      (kind,key,recorded_at,encoded,prev,digest))
    return cursor.lastrowid

def verify(db):
    previous='0'*64;count=0
    for r in db.execute('SELECT * FROM ql_ledger ORDER BY seq'):
        expected=hashlib.sha256(canonical([previous,r['kind'],r['event_key'],r['recorded_at'],r['payload']]).encode()).hexdigest()
        if r['previous_hash']!=previous or r['digest']!=expected:
            raise ValueError(f"Ledger integrity failure at sequence {r['seq']}")
        previous=r['digest'];count+=1
    return dict(records=count,head=previous,scope='Integrity detection, not protection against a database administrator')
