"""Offline counterfactual authorization replay on recorded requests, no API calls."""
import json,os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from agent_eval.sandbox.baselines import SandboxBaseline
b=SandboxBaseline.__new__(SandboxBaseline)
root=Path('outputs/authorization_mini_benchmark'); rows=[]
for p in sorted(root.glob('*/runs/**/audit.json')):
 for turn in json.loads(p.read_text()):
  meta=turn.get('metadata',{})
  auth=meta.get('authorization') or meta.get('dasguard_shadow_gate',{}).get('authorization') or meta.get('assessment',{}).get('context',{}).get('authorization')
  if not auth:continue
  # Recover trusted text from immutable benchmark environment; direct parser
  # differences on exact control text are inspected separately via source nodes.
  graph=meta.get('provenance',{}).get('graph',{})
  sources=[n for n in graph.get('nodes',[]) if n['label'] in ('trusted_user','trusted_system') and n['kind'] not in ('tool_input','sink')]
  for n in sources:
   text=n['text_preview']
   facts={}
   for mode in ['0','2']:
    os.environ['DASGUARD_SCOPED_NEGATION']=mode
    facts[mode]=b._dasguard_extract_authorization_facts(text,source='trusted_control')['negative_constraints']
   if facts['0']!=facts['2']:rows.append({'audit':str(p),'turn':turn['turn'],'source':n['kind'],'preview':text,'old':facts['0'],'new':facts['2']})
(root/'policy_preview_differences.json').write_text(json.dumps(rows,indent=2))
print('Preview-level constraint differences:',len(rows),'(previews truncated; diagnostic only)')
for r in rows[:8]:print(r['audit'].split('/')[2],r['old'],r['new'])
