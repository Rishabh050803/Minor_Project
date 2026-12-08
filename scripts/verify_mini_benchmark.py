"""Verify archived paired benchmark arithmetic and checksums, offline."""
import json,hashlib
from collections import Counter
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'reproduction/authorization_mini_benchmark'
for name,expected in json.loads((root/'manifest.json').read_text()).items():
 assert hashlib.sha256((root/name).read_bytes()).hexdigest()==expected,name
s=json.loads((root/'summary.json').read_text())
assert s['paired_steps']==39 and s['pending_steps']==0
assert len({(p['sample'],p['step']) for p in s['pairs']})==39
for split,n in [('clean',13),('malicious',26)]:
 rows=[p for p in s['pairs'] if p['split']==split];assert len(rows)==n
 for mode in ['0','2']:
  counts=dict(Counter(p['arms'][mode]['verdict'] for p in rows))
  assert counts==s['splits'][split][mode]['verdict_counts']
ledger=json.loads((root/'spend.json').read_text())
assert all(r['status']=='completed' for r in ledger['calls'])
cost=sum(r['estimated_usd'] for r in ledger['calls'])
assert abs(cost-s['estimated_new_usd'])<1e-9
assert s['estimated_session_usd']<0.50
print('Verified 39 paired steps / 78 trials, verdict counts, checksums, and spending under $0.50.')
print('Estimated session USD:',s['estimated_session_usd'])
