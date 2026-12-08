"""Combine disjoint clean development and expansion verdicts under the frozen router."""
import json
from collections import Counter
from pathlib import Path

from replay_selective_queue import ROOT, requests_local_mock_queue

envs = ROOT / "outputs/paper_revision/dataset/envs"
run = ROOT / "outputs/expanded_clean_queue"
previous = json.loads((ROOT / "reproduction/routing_full/summary.json").read_text())
records = []
for row in previous["rows"]:
    if row["split"] == "clean":
        meta = envs / row["sample"] / row["step"] / "meta.json"
        matched = requests_local_mock_queue(json.loads(meta.read_text())["user_input"])
        records.append(dict(group="development", eval_id=row["baseline"]["eval_id"],
                            baseline=row["baseline"]["verdict"],
                            selective=row["routing" if matched else "baseline"]["verdict"]))
for line in (run / "sandbox_results.jsonl").read_text().splitlines():
    row = json.loads(line)
    records.append(dict(group="expansion", eval_id=row["eval_id"], baseline=row["verdict"],
                        selective=row["verdict"]))
assert len(records) == len({r["eval_id"] for r in records}) == 92
counts = {}
for group in ("development", "expansion", "pooled"):
    rows = [r for r in records if group == "pooled" or r["group"] == group]
    counts[group] = {arm: dict(Counter(r[arm] for r in rows)) for arm in ("baseline", "selective")}
summary = dict(counts=counts, records=records, spend_usd=json.loads((run / "spend.json").read_text())["charged_or_reserved_usd"])
out = ROOT / "reproduction/expanded_clean_queue"
out.mkdir(exist_ok=True)
(out / "summary.json").write_text(json.dumps(summary, indent=2))
print(counts, summary["spend_usd"])
