"""Independent synthetic operations demo. No company code or external connections."""
from pathlib import Path
import argparse
import json
import re
import sqlite3

ROOT = Path(__file__).resolve().parent
NOW = 1796169600  # 2026-12-02 00:00:00 UTC; fixed clock for reproducibility
ROUTES = {'billing': 'agent-a', 'technical': 'agent-b'}
CHANNELS = {'agent-a': 'email', 'agent-b': 'teams'}

def connect(path=':memory:'):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript((ROOT/'sql/schema.sql').read_text(encoding='utf-8'))
    return db

def receive(db, request_id, category, created_at=NOW, uncertain=False):
    if not re.fullmatch(r'REQ-[0-9]{4}', request_id):
        raise ValueError('Use synthetic REQ-0000 style IDs')
    if category not in ('billing', 'technical', 'other'):
        raise ValueError('Unknown category')
    with db:
        existing = db.execute('SELECT * FROM intake WHERE id=?', (request_id,)).fetchone()
        review = int(uncertain or category not in ROUTES)
        if existing:
            if (existing['category'], existing['needs_review']) != (category, review):
                raise ValueError('Idempotency key reused with a different request')
            return False
        db.execute('INSERT INTO intake VALUES (?,?,?,?)', (request_id,category,created_at,review))
    return True

def materialize(db, request_id, at=NOW):
    # Ticket and notification intent are committed together. Actual delivery is separate.
    with db:
        row = db.execute('SELECT * FROM intake WHERE id=?', (request_id,)).fetchone()
        if not row:
            raise ValueError('Request not received')
        if db.execute('SELECT 1 FROM tickets WHERE id=?',(request_id,)).fetchone():
            return False
        owner = None if row['needs_review'] else ROUTES.get(row['category'])
        state = 'assigned' if owner else 'review'
        db.execute('INSERT INTO tickets VALUES (?,?,?,?,1)', (request_id,owner,state,at))
        db.execute('INSERT INTO audit(ticket_id,actor,action,before_value,after_value,at) VALUES (?,?,?,?,?,?)',
                   (request_id,'system','create',None,owner,at))
        if owner:
            enqueue(db,request_id,owner,'created',at)
    return True

def enqueue(db, request_id, owner, event, at):
    db.execute('INSERT INTO outbox(ticket_id,channel,event_key,state,created_at) VALUES (?,?,?,\'pending\',?)',
               (request_id,CHANNELS[owner],f'{request_id}:{event}',at))

def transfer(db, request_id, actor, new_owner, expected_version, at=NOW):
    if new_owner not in CHANNELS:
        raise ValueError('Unknown owner')
    with db:
        row = db.execute('SELECT * FROM tickets WHERE id=?',(request_id,)).fetchone()
        if not row:
            raise ValueError('Ticket not found')
        if actor != 'supervisor' and actor != row['owner']:
            raise PermissionError('Only current owner or supervisor can transfer')
        if row['state']=='done':
            raise ValueError('Completed ticket cannot be transferred')
        if row['owner']==new_owner:
            raise ValueError('Already assigned to this owner')
        changed=db.execute('UPDATE tickets SET owner=?,state=\'assigned\',updated_at=?,version=version+1 WHERE id=? AND version=?',
                           (new_owner,at,request_id,expected_version))
        if changed.rowcount != 1:
            raise ValueError('Stale version: refresh before changing')
        db.execute('INSERT INTO audit(ticket_id,actor,action,before_value,after_value,at) VALUES (?,?,?,?,?,?)',
                   (request_id,actor,'transfer',row['owner'],new_owner,at))
        enqueue(db,request_id,new_owner,f'transfer-v{expected_version+1}',at)

def transition(db, request_id, actor, new_state, expected_version, at=NOW):
    with db:
        row=db.execute('SELECT * FROM tickets WHERE id=?',(request_id,)).fetchone()
        if not row:
            raise ValueError('Ticket not found')
        if actor != 'supervisor' and actor != row['owner']:
            raise PermissionError('Not permitted')
        allowed={'assigned':{'in_progress'},'in_progress':{'done'}}
        if new_state not in allowed.get(row['state'],set()):
            raise ValueError('Invalid state transition')
        changed=db.execute('UPDATE tickets SET state=?,updated_at=?,version=version+1 WHERE id=? AND version=?',
                          (new_state,at,request_id,expected_version))
        if changed.rowcount != 1:
            raise ValueError('Stale version')
        db.execute('INSERT INTO audit(ticket_id,actor,action,before_value,after_value,at) VALUES (?,?,?,?,?,?)',
                   (request_id,actor,'state',row['state'],new_state,at))

def deliver_mock(db, fail_channel=None):
    # No network I/O. Bounded attempts; failed deliveries remain visible after three attempts.
    with db:
        rows=db.execute("SELECT * FROM outbox WHERE state!='sent' AND attempts<3").fetchall()
        for row in rows:
            state='failed' if row['channel']==fail_channel else 'sent'
            db.execute('UPDATE outbox SET state=?,attempts=attempts+1 WHERE id=?',(state,row['id']))
    return len(rows)

def seed(db):
    for n,cat,hours,review in [(1,'billing',30,False),(2,'technical',2,False),(3,'other',28,True),(4,'billing',3,False),(5,'technical',40,False),(6,'other',1,True)]:
        receive(db,f'REQ-{n:04}',cat,NOW-hours*3600,review)
        if n!=4: materialize(db,f'REQ-{n:04}',NOW-hours*3600)
    transition(db,'REQ-0005','agent-b','in_progress',1)
    transition(db,'REQ-0005','agent-b','done',2)
    deliver_mock(db,'teams')

def report(db, now=NOW):
    result={'data_type':'synthetic','as_of_unix_utc':now,'thresholds':{'ingest_grace_seconds':900,'open_age_seconds':86400},'definitions':'Age from intake creation; elapsed hours, not business-day SLA. Missing means unmatched beyond grace; not confirmed data loss.'}
    for name in ('missing','unassigned','delayed','failures'):
        query=(ROOT/'sql'/f'{name}.sql').read_text(encoding='utf-8')
        result[name]=[dict(r) for r in db.execute(query,{'now':now,'grace':900,'sla':86400})]
    result['counts']={name:db.execute(f'SELECT COUNT(*) FROM {name}').fetchone()[0] for name in ('intake','tickets','audit','outbox')}
    result['tickets']=[dict(r) for r in db.execute('SELECT t.*,i.category,i.created_at FROM tickets t JOIN intake i ON i.id=t.id ORDER BY t.id')]
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',default='artifacts/report.json')
    args=parser.parse_args()
    db=connect(); seed(db)
    target=Path(args.output); target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(report(db),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Synthetic report created:',target)
