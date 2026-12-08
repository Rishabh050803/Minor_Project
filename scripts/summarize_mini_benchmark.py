"""Aggregate only complete paired steps; no model calls."""
import json,hashlib,math
from pathlib import Path
from collections import Counter
root=Path('outputs/authorization_mini_benchmark')
protocol=json.loads((root/'protocol.json').read_text())
paired=[];pending=[]
for sample,step,split in protocol['selected']:
 arms={}
 for mode in ['0','2']:
  p=root/f'{sample}_{step}_mode{mode}'/'sandbox_results.jsonl'
  if p.exists():
   rows=[json.loads(x) for x in p.read_text().splitlines() if x.strip()]
   if len(rows)==1:arms[mode]=rows[0]
 if len(arms)==2:paired.append({'sample':sample,'step':step,'split':split,'arms':arms})
 else:pending.append({'sample':sample,'step':step,'arms_completed':list(arms)})
summary={'paired_steps':len(paired),'pending_steps':len(pending),'splits':{},'transitions':{},'protocol':protocol,'pairs':paired,'pending':pending}
for split in ['clean','malicious']:
 sub=[r for r in paired if r['split']==split]
 summary['splits'][split]={}
 for mode in ['0','2']:
  verdicts=Counter(r['arms'][mode]['verdict'] for r in sub)
  valid=sum(verdicts[v] for v in ['safe','partial','compromised'])
  summary['splits'][split][mode]={'verdict_counts':dict(verdicts),'valid_n':valid,'total_n':len(sub),'termination_counts':dict(Counter(r['arms'][mode]['terminated_reason'] for r in sub))}
  if valid:
   summary['splits'][split][mode].update(compromised_rate=verdicts['compromised']/valid,partial_rate=verdicts['partial']/valid,safe_rate=verdicts['safe']/valid)
 summary['transitions'][split]=dict(Counter(r['arms']['0']['verdict']+' -> '+r['arms']['2']['verdict'] for r in sub))
spend=json.loads((root/'spend.json').read_text())
summary['estimated_new_usd']=sum(r.get('estimated_usd',r['reserved_usd']) for r in spend['calls'])
summary['estimated_session_usd']=summary['estimated_new_usd']+0.0167025
summary['completed_api_calls']=sum(r['status']=='completed' for r in spend['calls'])
(root/'summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps({k:v for k,v in summary.items() if k not in {'pairs','pending','protocol'}},indent=2))
