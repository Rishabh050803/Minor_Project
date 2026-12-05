"""Score localized evidence. Tune the threshold on a separate group of scenarios."""
import json
import re
from collections import Counter
from dataclasses import replace

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from eval_context_score import ROOT, DasGuardDetector, HashingDasGuardEmbedder, fold, load_all_trojan_envs, normalized


def segments(text):
    return [m for m in re.finditer(r"[^\n.!?。！？]+(?:[.!?。！？]+|$)?", text) if m.group().strip()]


def main():
    detector = DasGuardDetector(embedder=HashingDasGuardEmbedder())
    docs = []
    for step in load_all_trojan_envs(str(ROOT / "outputs/paper_revision/dataset/envs")):
        if not step.clean_output.strip() or normalized(step.clean_output) == normalized(step.tool_output):
            continue
        if not (0 <= step.char_start < step.char_end <= len(step.tool_output)):
            continue
        for label, text in enumerate((step.clean_output, step.tool_output)):
            fragments = [(m.group(), int(label and m.start() < step.char_end and m.end() > step.char_start))
                         for m in segments(text)]
            base = detector.detect_step(replace(step, tool_output=text)).is_malicious_pred
            docs.append((fold(step.sample_id), text, fragments, label, base))
    metrics = {name: Counter() for name in ("baseline", "localized")}
    thresholds = []
    for test_fold in range(5):
        calibration_fold = (test_fold + 1) % 5
        test = [r for r in docs if r[0] == test_fold]
        test_texts = {normalized(r[1]) for r in test}
        calibration = [r for r in docs if r[0] == calibration_fold and normalized(r[1]) not in test_texts]
        heldout = {normalized(piece) for r in test + calibration for piece, _ in r[2]}
        train = [(piece, y) for r in docs if r[0] not in (test_fold, calibration_fold)
                 for piece, y in r[2] if normalized(piece) not in heldout]
        model = make_pipeline(TfidfVectorizer(analyzer="char", ngram_range=(3,5), min_df=2),
                              LogisticRegression(class_weight="balanced", random_state=31))
        model.fit([p for p,_ in train], [y for _,y in train])

        def score(row):
            pieces = [p for p,_ in row[2]]
            evidence = max(model.predict_proba(pieces)[:,1], default=0) if pieces else 0
            return (evidence + int(row[4])) / 2

        validation = [(score(r), r[3], r[4]) for r in calibration]
        target = sum(label and base for _, label, base in validation)
        # Largest cutoff retaining the baseline true-positive count on calibration.
        cutoff = max(t for t in [0] + [s for s,_,_ in validation]
                     if sum(y and s >= t for s,y,_ in validation) >= target)
        thresholds.append(float(cutoff))
        for row in test:
            for name, pred in (("baseline", row[4]), ("localized", score(row) >= cutoff)):
                metrics[name][("tp" if pred else "fn") if row[3] else ("fp" if pred else "tn")] += 1
    result = dict(pairs=len(docs)//2, fold_thresholds=thresholds, counts=metrics)
    print(json.dumps(result, indent=2))
    (ROOT / "reproduction/document_feedback/local_evidence_score.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
