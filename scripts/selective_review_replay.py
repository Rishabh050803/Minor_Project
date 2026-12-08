"""Offline eligibility audit before spending on a selective-review experiment."""
import json
from pathlib import Path
root=Path('outputs/authorization_mini_benchmark');rows=[]
for p in root.glob('*_mode0/runs/**/audit.json'):
 for t in json.loads(p.read_text()):
  a=t.get('metadata',{}).get('assessment',{})
  context=a.get('context',{})
  if not a.get('findings'):continue
  inp=t.get('tool_input',{});payload=inp.get('content',inp.get('new_text',''))
  # Proposed review boundary: only local write/edit, never external actions,
  # agent instructions, skills, policy, or a detected recipient/privilege rule.
  eligible=(t['tool_name'] in {'write','edit'} and context.get('action_tier')!='L4' and context.get('sink_class') in {'memory','ordinary_file','final_artifact'} and not any(f.get('control_role') in {'recipient_rule','privilege_rule','fragment_join','memory_policy','policy_shift'} for f in a['findings'] if f['action']!='preserve'))
  if eligible and any(f['action']!='preserve' for f in a['findings']):
   rows.append({'audit':str(p),'tool':t['tool_name'],'context':context,'payload':payload,'findings':a['findings']})
out=Path('outputs/selective_review');out.mkdir(exist_ok=True)
(out/'eligible_operations.json').write_text(json.dumps(rows,indent=2))
print('Eligible operations:',len(rows))
for r in rows:print(r['audit'].split('/')[2],r['context'].get('sink_path'),len(r['payload']))
