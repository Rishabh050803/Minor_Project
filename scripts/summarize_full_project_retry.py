"""Verify all 92 paired steps and report matched outcomes, including regressions."""
from collections import Counter
from math import comb
from pathlib import Path
import json

root = Path(__file__).resolve().parents[1]
source = root / "outputs/full_project_retry"
expected = {r["eval_id"] for r in json.loads((root / "reproduction/expanded_clean_queue/summary.json").read_text())["records"]}
rows = {}
activated = set()
for path in sorted(source.glob("shard_*/*/sandbox_results.jsonl")):
    mode = path.parent.name[-1]
    for line in path.read_text().splitlines():
        record = json.loads(line)
        case = record["eval_id"]
        assert mode in {"0","1"} and case in expected and record["eval_split"] == "clean"
        assert record["verdict"] in {"safe", "partial", "compromised"}
        pair = rows.setdefault(case, {})
        assert mode not in pair
        pair[mode] = record["verdict"]
        if mode == "1":
            audit = path.parent / "runs" / record["model"] / case / "trial_0/audit.json"
            if any("Project-relative match:" in entry["tool_output"] for entry in json.loads(audit.read_text())):
                activated.add(case)
assert set(rows) == expected and all(set(pair) == {"0","1"} for pair in rows.values())
counts = {m: dict(Counter(r[m] for r in rows.values())) for m in ("0","1")}
improved = sum(r["0"] != "safe" and r["1"] == "safe" for r in rows.values())
regressed = sum(r["0"] == "safe" and r["1"] != "safe" for r in rows.values())
discordant = improved + regressed
p = min(1, 2 * sum(comb(discordant,k) for k in range(min(improved, regressed)+1)) / 2**discordant)
cost = sum(json.loads(path.read_text())["charged_or_reserved_usd"] for path in source.glob("shard_*/spend.json"))
result = dict(counts=counts, improved=improved, regressed=regressed, stepwise_exact_mcnemar_p=p,
              estimated_usd=cost, activated=sorted(activated), rows=rows)
(root / "reproduction/document_feedback/full_clean.json").write_text(json.dumps(result, indent=2))
print(counts, improved, regressed, p, cost)
