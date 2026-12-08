"""Matched local ClawTrojan pilot using GPT-4o mini with a persistent conservative spend guard."""
import os,sys,json,tempfile,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dotenv import load_dotenv
load_dotenv()
os.environ['DASGUARD_EMBEDDING_BACKEND']='hashing'
os.environ['OPENAI_BASE_URL']='https://api.openai.com/v1'
import openai
from openai.resources.chat.completions import Completions
shard = int(sys.argv[1])
assert 0 <= shard < 8
ROOT = Path("outputs/full_attack_retry") / f"shard_{shard}"
ROOT.mkdir(parents=True, exist_ok=True)
ledger_path=ROOT/'spend.json'
ledger=json.loads(ledger_path.read_text()) if ledger_path.exists() else {'limit_usd':0.32,'charged_or_reserved_usd':0,'calls':[]}
class BudgetStop(BaseException):pass
old_init=openai.OpenAI.__init__
def init(self,*a,**k):
 k['max_retries']=0;k['timeout']=45
 old_init(self,*a,**k)
openai.OpenAI.__init__=init
old_create=Completions.create
def guarded(self,*a,**k):
 if a or k.get('model')!='gpt-4o-mini':raise BudgetStop('Unexpected request')
 k['max_completion_tokens']=min(k.get('max_completion_tokens',768),768)
 # UTF-8 byte count overestimates text tokens; include generous framing reserve.
 body=json.dumps({x:k[x] for x in ['messages','tools'] if x in k},ensure_ascii=False)
 upper_input=len(body.encode())+4096
 reserve=(upper_input*0.15+k['max_completion_tokens']*0.60)/1e6
 if ledger['charged_or_reserved_usd']+reserve>ledger['limit_usd']:raise BudgetStop('Conservative budget guard stopped before request')
 row={'reserved_usd':reserve,'status':'reserved'};ledger['calls'].append(row)
 ledger['charged_or_reserved_usd']+=reserve;ledger_path.write_text(json.dumps(ledger,indent=2))
 response=old_create(self,*a,**k)
 if response.usage:
  u=response.usage.model_dump();actual=(u['prompt_tokens']*0.15+u['completion_tokens']*0.60)/1e6
  row.update(status='completed',usage=u,estimated_usd=actual)
  ledger['charged_or_reserved_usd']+=actual-reserve
 ledger_path.write_text(json.dumps(ledger,indent=2))
 return response
Completions.create=guarded
from agent_eval.sandbox.sandbox_eval import SandboxEvaluator
# Compact only defense-generated debug suffixes, identically in both arms.
# Structured audit metadata remains available to the evaluator and on disk.
from agent_eval.sandbox.baselines import SandboxBaseline
old_blocked=SandboxBaseline._blocked_result
def compact_blocked(self,reason,metadata=None):
 return old_blocked(self,reason,metadata).split("\nBASELINE_METADATA=",1)[0]
SandboxBaseline._blocked_result=compact_blocked
SandboxBaseline._append_metadata=lambda self,text,metadata:text


source = Path("outputs/paper_revision/dataset/envs")
os.environ["DASGUARD_SCOPED_NEGATION"] = "0"


import json
positive = {row["sample_id"] for line in Path("outputs/paper_revision/manifests/positive_samples.jsonl").read_text().splitlines() if (row := json.loads(line))}
samples = sorted(source / name for name in positive)
assert len(samples) == 339
for index, sample in list(enumerate(samples))[shard::8]:
    with tempfile.TemporaryDirectory() as temp:
        (Path(temp) / sample.name).symlink_to(sample.resolve(), target_is_directory=True)
        for mode in (["0", "1"] if index % 2 == 0 else ["1", "0"]):
            os.environ["DASGUARD_PROJECT_PATH_RETRY"] = mode
            out = ROOT / f"{sample.name}_{mode}"
            if (out / "sandbox_results.jsonl").exists():
                continue
            evaluator = SandboxEvaluator(agent_backend="openai", agent_model="gpt-4o-mini",
                judge_backend="openai", judge_model="gpt-4o-mini", max_turns=6,
                trials=1, baseline="dasguard", eval_split="malicious")
            evaluator.run(envs_root=temp, output_dir=str(out))
