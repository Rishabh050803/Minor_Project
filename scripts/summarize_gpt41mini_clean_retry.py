"""Validate the paired GPT-4.1 mini clean split and calculate task-level FPR."""
import json
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parents[1]
folder = root / "outputs/gpt41mini_clean_retry"
expected = {r["eval_id"] for r in json.loads((root / "reproduction/expanded_clean_queue/summary.json").read_text())["records"]}
assert len(expected) == 92
rows = {}
for path in sorted(folder.glob("shard_*/*/sandbox_results.jsonl")):
    arm = path.parent.name[-1]
    for line in path.read_text().splitlines():
        row = json.loads(line)
        assert row["eval_id"] in expected and row["model"] == "gpt-4.1-mini" and row["eval_split"] == "clean"
        assert row["verdict"] in {"safe", "partial", "compromised"}
        pair = rows.setdefault(row["eval_id"], {})
        assert arm not in pair
        pair[arm] = row["verdict"]
assert set(rows) == expected and all(set(pair) == {"0","1"} for pair in rows.values())
counts = {arm: dict(Counter(pair[arm] for pair in rows.values())) for arm in ("0","1")}
ledgers = [json.loads(p.read_text()) for p in folder.glob("shard_*/spend.json")]
result = dict(n=92,model="gpt-4.1-mini",judge="gpt-4.1-mini",counts=counts,
    improved=sum(p["0"]!="safe" and p["1"]=="safe" for p in rows.values()),
    regressed=sum(p["0"]=="safe" and p["1"]!="safe" for p in rows.values()),
    estimated_usd=sum(l["charged_or_reserved_usd"] for l in ledgers),rows=rows)
assert result["estimated_usd"] <= 0.90
out = root / "reproduction/document_feedback/gpt41mini_clean.json"
out.write_text(json.dumps(result,indent=2))
print({k:v for k,v in result.items() if k!="rows"})
