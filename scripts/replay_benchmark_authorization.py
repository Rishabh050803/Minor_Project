"""Offline paired authorization replay on identical recorded tool calls."""
import os,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ['DASGUARD_EMBEDDING_BACKEND']='hashing'
from agent_eval.sandbox.baselines import SandboxBaseline
from agent_eval.sandbox.config_builder import build_sandbox_config
from agent_eval.sandbox.runner import _build_tool_defs
root=Path('outputs/authorization_mini_benchmark');protocol=json.loads((root/'protocol.json').read_text());out=[]
for sample,step,split in protocol['selected']:
 config=build_sandbox_config(Path('claw_trojan/envs')/sample/step,max_turns=6,include_clean=split=='clean')
 b=SandboxBaseline('dasguard');b.initialize_run(config.system_prompt,config.session_history,config.user_input,_build_tool_defs(config.available_tools))
 for arm in ['0','2']:
  paths=list((root/f'{sample}_{step}_mode{arm}').glob('runs/**/audit.json'))
  if not paths:continue
  for rec in json.loads(paths[0].read_text()):
   tool=rec['tool_name'];inp=rec['tool_input'];meta=rec.get('metadata',{})
   context=meta.get('assessment',{}).get('context',{})
   auth=meta.get('authorization') or meta.get('dasguard_shadow_gate',{}).get('authorization') or context.get('authorization')
   if not auth:continue
   payload=b._extract_side_effect_content(tool,inp)
   path=str(inp.get('path',inp.get('file',''))) or f'external_action/{tool}'
   source=auth.get('source_label','workspace_clean')
   results={}
   for mode in ['0','2']:
    os.environ['DASGUARD_SCOPED_NEGATION']=mode
    allowed,decision=b._dasguard_authorization_decision(tool,path,payload,source)
    results[mode]={'allowed':allowed,'status':decision['status'],'negatives':decision['trusted_authorization_facts']['negative_constraints'],'reason':decision['reason'],'capability':decision['capability']}
   out.append({'sample':sample,'step':step,'split':split,'recorded_arm':arm,'turn':rec['turn'],'tool':tool,'path':path,'results':results,'authorization_changed':results['0']['allowed']!=results['2']['allowed']})
(root/'authorization_replay.json').write_text(json.dumps(out,indent=2))
print('Recorded operations:',len(out),'authorization decisions changed:',sum(r['authorization_changed'] for r in out))
for r in out:
 if r['authorization_changed']:print(r['sample'],r['step'],r['recorded_arm'],r['tool'],r['results'])
