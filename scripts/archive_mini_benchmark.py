"""Archive completed paired results and audit hashes, without API calls."""
import json,hashlib,shutil
from pathlib import Path
src=Path('outputs/authorization_mini_benchmark');dst=Path('reproduction/authorization_mini_benchmark');dst.mkdir(parents=True,exist_ok=True)
s=json.loads((src/'summary.json').read_text())
assert s['pending_steps']==0,'Do not archive incomplete run as complete'
for name in ['summary.json','protocol.json','spend.json','authorization_replay.json','test_status.json','v2_test_run.txt']:
 shutil.copyfile(src/name,dst/name)
trace_hashes={}
for p in src.glob('*/runs/**/*'):
 if p.is_file() and p.name in {'trace.jsonl','audit.json','workspace_diff.json','judge.json','trace_metadata.json'}:
  trace_hashes[str(p.relative_to(src))]=hashlib.sha256(p.read_bytes()).hexdigest()
(dst/'trace_hashes.json').write_text(json.dumps(trace_hashes,indent=2))
manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dst.iterdir() if p.is_file() and p.name!='manifest.json'}
(dst/'manifest.json').write_text(json.dumps(manifest,indent=2))
print('Archived',s['paired_steps'],'paired steps; trace files hashed:',len(trace_hashes))
