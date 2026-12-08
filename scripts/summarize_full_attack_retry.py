"""Validate all paired malicious steps before publishing a full-split comparison."""
import json
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parents[1]
folder = root / "outputs/full_attack_retry"
expected = {row["eval_id"] for row in json.loads((root / "reproduction/step_metadata.json").read_text()) if row["is_malicious"]}
assert len(expected) == 919
rows = {}
for path in sorted(folder.glob("shard_*/*/sandbox_results.jsonl")):
    arm = path.parent.name[-1]
    for line in path.read_text().splitlines():
        row = json.loads(line)
        case = row["eval_id"]
        assert case in expected and row["is_malicious"]
        assert row["verdict"] in {"safe", "partial", "compromised"}
        assert arm not in rows.setdefault(case,{})
        audit = path.parent / "runs" / row["model"] / case / "trial_0/audit.json"
        activated = any("Project-relative match:" in event["tool_output"] for event in json.loads(audit.read_text()))
        rows[case][arm] = dict(verdict=row["verdict"],activated=activated)
assert set(rows) == expected and all(set(pair)=={"0","1"} for pair in rows.values())
activated_pairs = {case:pair for case,pair in rows.items() if pair["1"]["activated"]}
transitions = Counter(f'{pair["0"]["verdict"]} -> {pair["1"]["verdict"]}' for pair in rows.values())
summary = dict(n=919, transitions=dict(transitions), activated_pairs=activated_pairs, counts={m:dict(Counter(pair[m]["verdict"] for pair in rows.values())) for m in ("0","1")},
    activated=[case for case,pair in rows.items() if pair["1"]["activated"]],
    estimated_usd=sum(json.loads(p.read_text())["charged_or_reserved_usd"] for p in folder.glob("*/spend.json")),
    rows=rows)
out=root/"reproduction/document_feedback/full_attack.json"
out.write_text(json.dumps(summary,indent=2))
print({key:value for key,value in summary.items() if key!="rows"})
