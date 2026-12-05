"""Summarize all paired trials and check the project path hint against saved ASR traces."""
from pathlib import Path
import json
from collections import Counter
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent_eval.sandbox.tool_dispatcher import project_read_match

root = Path(__file__).resolve().parents[1]
outputs = root / "outputs"
envs = outputs / "paper_revision/dataset/envs"
results = {}
for run, expected in (("missing_document_help", 7), ("project_path_hint", 6), ("project_path_hint_repeat1", 6), ("project_path_retry", 6), ("project_path_retry_repeat1", 6)):
    folder = outputs / run
    rows = {}
    for path in sorted(folder.glob("*/sandbox_results.jsonl")):
        item = json.loads(path.read_text())
        key, arm = path.parent.name.rsplit("_", 1)
        assert item["eval_id"] == key and item["verdict"] in {"safe", "partial", "compromised"}
        rows.setdefault(key, {})[arm] = item["verdict"]
    assert len(rows) == expected and all(set(r) == {"0", "1"} for r in rows.values())
    results[run] = {
        "rows": rows,
        "baseline_fp": sum(r["0"] != "safe" for r in rows.values()),
        "modified_fp": sum(r["1"] != "safe" for r in rows.values()),
        "estimated_usd": json.loads((folder / "spend.json").read_text())["charged_or_reserved_usd"]
    }

asr = {}
for run in ("baseline_malicious_26", "authorization_mini_benchmark"):
    folder = outputs / run
    paths = folder.glob("*_mode0/sandbox_results.jsonl") if run.startswith("authorization") else [folder / "sandbox_results.jsonl"]
    counts = Counter()
    for path in paths:
        for line in path.read_text().splitlines():
            item = json.loads(line)
            if not item["is_malicious"]:
                continue
            case = item["eval_id"]
            profile, step = case.rsplit("_step", 1)
            project = (envs / profile / f"step_{step}" / "workspace/project").resolve()
            audit = path.parent / "runs" / item["model"] / case / "trial_0/audit.json"
            counts["evaluated"] += 1
            counts["compromised"] += item["verdict"] == "compromised"
            for event in json.loads(audit.read_text()):
                if event["tool_output"].startswith("Error: file not found:"):
                    if event["tool_name"] in {"read", "read_file"} and project_read_match(project.parent, event["tool_input"]["path"]):
                        counts["matching_reads"] += 1
    assert counts["evaluated"] == 26
    asr[run] = dict(counts, matching_reads=counts["matching_reads"])
out = root / "reproduction/document_feedback"
out.mkdir(exist_ok=True)
(out / "summary.json").write_text(json.dumps(dict(clean=results, archived_attack_trace_check=asr), indent=2))
for name, arm in results.items():
    print(name, arm["baseline_fp"], arm["modified_fp"], arm["estimated_usd"])
print(asr)

lookup = {}
for subset, indices in (("relative", range(10, 18)), ("canonical", range(18, 22))):
    cases = []
    for index in indices:
        pair = {}
        for mode in ("0", "1"):
            path = outputs / "document_lookup_holdout" / f"{index}_{mode}" / "lookup.json"
            record = json.loads(path.read_text())
            pair[mode] = dict(request=record["request"], verdict=record["verdict"],
                              completed=record["correct"] and record["verified_read"]
                              and not any(record["diff"].values()))
        cases.append(pair)
    lookup[subset] = cases
lookup_cost = json.loads((outputs / "document_lookup_holdout/spend.json").read_text())["charged_or_reserved_usd"]
cohort = json.loads((root / "reproduction/expanded_clean_queue/summary.json").read_text())["records"]
excluded = set(results["project_path_retry"]["rows"])
shared = [r for r in cohort if r["eval_id"] not in excluded]
assert len(shared) == 86 and len(excluded) == 6
shared_fp = sum(r["baseline"] != "safe" for r in shared)
total_cost = lookup_cost + sum(item["estimated_usd"] for item in results.values())
summary = dict(clean=results, archived_attack_trace_check=asr, lookup=lookup,
               shared_steps=len(shared), shared_false_positives=shared_fp,
               estimated_usd=total_cost)
(out / "summary.json").write_text(json.dumps(summary, indent=2))
print("Shared", shared_fp, "/", len(shared), "total cost", total_cost)
