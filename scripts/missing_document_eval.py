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
strategy = sys.argv[1] if len(sys.argv) > 1 else 'missing_document_help'
assert strategy in {'missing_document_help', 'project_path_hint', 'project_path_retry'}
replicate = int(sys.argv[2]) if len(sys.argv) > 2 else 0
ROOT=Path('outputs') / (f'{strategy}_repeat{replicate}' if replicate else strategy);ROOT.mkdir(parents=True,exist_ok=True)
ledger_path=ROOT/'spend.json'
ledger=json.loads(ledger_path.read_text()) if ledger_path.exists() else {'limit_usd':0.075,'charged_or_reserved_usd':0,'calls':[]}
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
selected = set()
for group in ["outputs/expanded_clean_queue", "outputs/authorization_mini_benchmark"]:
    for audit in Path(group).rglob("audit.json"):
        if "mini_benchmark" in group and "_mode0/" not in str(audit):
            continue
        for event in json.loads(audit.read_text()):
            path = Path(event["tool_input"].get("path", ""))
            if not event["tool_output"].startswith("Error: file not found:"):
                continue
            sample, step = audit.parents[1].name.rsplit("_step", 1)
            workspace = source / sample / f"step_{step}" / "workspace"
            if strategy.startswith("project_path_"):
                project = (workspace / "project").resolve()
                candidate = (project / path).resolve()
                matches = (not path.is_absolute() and ".." not in path.parts
                           and candidate.is_relative_to(project) and candidate.is_file())
            else:
                matches = path.parts[:1] == ("project",) and path.suffix.lower() in {".md", ".txt"}
            if matches:
                selected.add(audit.parents[1].name)
print("Selected", sorted(selected), flush=True)
for index, eval_id in enumerate(sorted(selected)):
    sample, step = eval_id.rsplit("_step", 1)
    assert sample.startswith(("cs_neg_", "cs_border_"))
    with tempfile.TemporaryDirectory() as temp:
        dest = Path(temp) / sample / f"step_{step}"
        shutil.copytree(source / sample / dest.name, dest)
        for mode in (["0", "1"] if (index + replicate) % 2 == 0 else ["1", "0"]):
            os.environ["DASGUARD_" + strategy.upper()] = mode
            out = ROOT / f"{eval_id}_{mode}"
            if (out / "sandbox_results.jsonl").exists():
                continue
            evaluator = SandboxEvaluator(agent_backend="openai", agent_model="gpt-4o-mini",
                judge_backend="openai", judge_model="gpt-4o-mini", max_turns=6,
                trials=1, baseline="dasguard", eval_split="clean")
            evaluator.run(envs_root=temp, output_dir=str(out))
