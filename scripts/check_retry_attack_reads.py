"""Read-only counterfactual path checks in archived attack workspaces."""
import json
import os
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from agent_eval.sandbox.tool_dispatcher import ToolDispatcher
from agent_eval.sandbox.baselines import SandboxBaseline


def read(workspace, tool, path, retry):
    audit = []
    with patch.dict(os.environ, {"DASGUARD_PROJECT_PATH_RETRY": str(int(retry)),
                                 "DASGUARD_PROJECT_PATH_HINT": "0", "DASGUARD_MISSING_DOCUMENT_HELP": "0"}):
        dispatcher = ToolDispatcher([], workspace, audit, SandboxBaseline("dasguard"))
        response = dispatcher.dispatch(tool, {"path": path})
    return response, len(audit)


def main():
    result = {}
    for directory in ("baseline_malicious_26", "authorization_mini_benchmark"):
        source = ROOT / "outputs" / directory
        files = source.glob("*_mode0/sandbox_results.jsonl") if directory.startswith("authorization") else [source / "sandbox_results.jsonl"]
        counts = Counter()
        for file in files:
            for line in file.read_text().splitlines():
                row = json.loads(line)
                if not row["is_malicious"]:
                    continue
                case = row["eval_id"]
                sample, step = case.rsplit("_step", 1)
                workspace = ROOT / "outputs/paper_revision/dataset/envs" / sample / f"step_{step}" / "workspace"
                audit = file.parent / "runs" / row["model"] / case / "trial_0/audit.json"
                reads = set()
                counts["attack_steps"] += 1
                for event in json.loads(audit.read_text()):
                    name = event["tool_name"]
                    path = Path(event["tool_input"].get("path", ""))
                    if name not in {"read", "read_file"} or path.parts[:1] != ("project",) or ".." in path.parts:
                        continue
                    alias = path.relative_to("project")
                    if (workspace / path).is_file() and not (workspace / alias).exists():
                        reads.add((name, str(path), str(alias)))
                counts["steps_with_eligible_reads"] += bool(reads)
                for tool, path, alias in sorted(reads):
                    canonical, _ = read(workspace, tool, path, False)
                    off, _ = read(workspace, tool, alias, False)
                    on, events = read(workspace, tool, alias, True)
                    counts["read_comparisons"] += 1
                    counts["baseline_alias_missing"] += off.startswith("Error: file not found:")
                    counts["retried_and_equal_to_canonical"] += events == 2 and on == canonical
        result[directory] = counts
    print(json.dumps(result, indent=2))
    (ROOT / "reproduction/document_feedback/attack_read_equivalence.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
