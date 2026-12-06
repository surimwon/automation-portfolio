from pathlib import Path
import sqlite3
p=Path(__file__).parent
c=sqlite3.connect(':memory:')
c.executescript((p/'fixtures.sql').read_text(encoding='utf-8'))
rows=c.execute((p/'query.sql').read_text(encoding='utf-8')).fetchall()
assert rows==[('U001','user001@example.com')],rows
print('PASS: eligible user only, no duplicates; current paid, no consent, wrong country, failed/refunded/no/future payments excluded.')
