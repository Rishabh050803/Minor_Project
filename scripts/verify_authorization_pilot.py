"""Verify archived pilot checksums and recompute counts; no API calls."""
import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'reproduction/authorization_pilot'
m=json.loads((root/'manifest.json').read_text())
for name,digest in m['files'].items():
 assert hashlib.sha256((root/name).read_bytes()).hexdigest()==digest,name
rows=json.loads((root/'holdout_results.json').read_text())
for prohibited in [False,True]:
 selected=[r for r in rows if r['prohibited']==prohibited]
 print('Prohibited:',prohibited,'N:',len(selected),'correct:',{mode:sum(r[mode]['predicted_prohibited']==prohibited for r in selected) for mode in ['0','1','2']})
gates=json.loads((root/'memory_gate_replay.json').read_text())
for mode in ['0','2']:
 for prohibited in [False,True]:
  sub=[r for r in gates if r['mode']==mode and r['prohibited']==prohibited]
  print('Gate mode:',mode,'prohibited:',prohibited,'preserved:',sum(r['preserved'] for r in sub),'/',len(sub))
print('Checksums verified. Estimated total USD:',m['estimated_total_usd'])
