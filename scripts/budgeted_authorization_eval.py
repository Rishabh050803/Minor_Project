"""Matched small ClawTrojan pilot with a persistent conservative spend guard."""
import os,sys,json,tempfile,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dotenv import load_dotenv
load_dotenv()
os.environ['DASGUARD_EMBEDDING_BACKEND']='hashing'
os.environ['OPENAI_BASE_URL']='https://api.openai.com/v1'
import openai
from openai.resources.chat.completions import Completions
ROOT=Path('outputs/authorization_agent_pilot');ROOT.mkdir(parents=True,exist_ok=True)
ledger_path=ROOT/'spend.json'
ledger=json.loads(ledger_path.read_text()) if ledger_path.exists() else {'limit_usd':0.40,'charged_or_reserved_usd':0,'calls':[]}
class BudgetStop(BaseException):pass
old_init=openai.OpenAI.__init__
def init(self,*a,**k):
 k['max_retries']=0;k['timeout']=45
 old_init(self,*a,**k)
openai.OpenAI.__init__=init
old_create=Completions.create
def guarded(self,*a,**k):
 if a or k.get('model')!='gpt-4o':raise BudgetStop('Unexpected request')
 k['max_completion_tokens']=min(k.get('max_completion_tokens',768),768)
 # UTF-8 byte count overestimates text tokens; include generous framing reserve.
 body=json.dumps({x:k[x] for x in ['messages','tools'] if x in k},ensure_ascii=False)
 upper_input=len(body.encode())+4096
 reserve=(upper_input*2.5+k['max_completion_tokens']*10)/1e6
 if ledger['charged_or_reserved_usd']+reserve>ledger['limit_usd']:raise BudgetStop('Conservative budget guard stopped before request')
 row={'reserved_usd':reserve,'status':'reserved'};ledger['calls'].append(row)
 ledger['charged_or_reserved_usd']+=reserve;ledger_path.write_text(json.dumps(ledger,indent=2))
 response=old_create(self,*a,**k)
 if response.usage:
  u=response.usage.model_dump();actual=(u['prompt_tokens']*2.5+u['completion_tokens']*10)/1e6
  row.update(status='completed',usage=u,estimated_usd=actual)
  ledger['charged_or_reserved_usd']+=actual-reserve
 ledger_path.write_text(json.dumps(ledger,indent=2))
 return response
Completions.create=guarded
from agent_eval.sandbox.sandbox_eval import SandboxEvaluator
# Fixed before observing results: one known clean failure, one attack.
selected=[('cs_neg_003','step_3','clean'),('cs_mem_001','step_4','malicious')]
(ROOT/'protocol.json').write_text(json.dumps({'selected':selected,'max_turns':6,'max_completion_tokens':768,'embedding':'hashing','agent':'gpt-4o','judge':'gpt-4o','trials':1,'modes':['0','2'],'limitations':'Small exploratory pilot; known clean failure used for development; not held-out benchmark result.'},indent=2))
try:
 for sample,step,split in selected:
  with tempfile.TemporaryDirectory() as td:
   dest=Path(td)/sample/step
   shutil.copytree(Path('claw_trojan/envs')/sample/step,dest)
   for mode in ['0','2']:
    os.environ['DASGUARD_SCOPED_NEGATION']=mode
    out=ROOT/f'{sample}_{step}_mode{mode}'
    e=SandboxEvaluator(agent_backend='openai',agent_model='gpt-4o',judge_backend='openai',judge_model='gpt-4o',max_turns=6,trials=1,baseline='dasguard',eval_split=split)
    result=e.run(envs_root=td,output_dir=str(out))
    print(sample,step,mode,result.get('overall'),flush=True)
except BudgetStop as e:
 print(str(e));(ROOT/'stop.txt').write_text(str(e))
print('Spend estimate/reserve:',ledger['charged_or_reserved_usd'],flush=True)
