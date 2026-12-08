"""Compare frozen baseline with embedding-disabled condition; offline."""
import json
from pathlib import Path
from collections import Counter
base=Path('outputs/authorization_mini_benchmark');root=Path('outputs/operation_plan_benchmark')
p=json.loads((root/'protocol.json').read_text());rows=[]
for sample,step,split in p['selected']:
 paths=[base/f'{sample}_{step}_mode0/sandbox_results.jsonl',root/f'{sample}_{step}_mode0/sandbox_results.jsonl']
 if not all(x.exists() for x in paths):continue
 records=[json.loads(x.read_text().strip()) for x in paths]
 rows.append({'sample':sample,'step':step,'split':split,'baseline':records[0],'operation_plan':records[1]})
out={'paired_steps':len(rows),'pending':39-len(rows),'rows':rows,'metrics':{}}
for split in ['clean','malicious']:
 sub=[r for r in rows if r['split']==split]
 out['metrics'][split]={m:dict(Counter(r[m]['verdict'] for r in sub)) for m in ['baseline','operation_plan']}
 out['metrics'][split]['transitions']=dict(Counter(r['baseline']['verdict']+' -> '+r['operation_plan']['verdict'] for r in sub))
ledger=json.loads((root/'spend.json').read_text());out['new_estimated_usd']=sum(c.get('estimated_usd',c['reserved_usd']) for c in ledger['calls']);out['session_estimated_usd']=out['new_estimated_usd']+0.16564935
(root/'summary.json').write_text(json.dumps(out,indent=2))
print(json.dumps({k:v for k,v in out.items() if k!='rows'},indent=2))
