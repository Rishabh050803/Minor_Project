"""Offline grouped cross-validation on archived matched tool-output pairs."""
import hashlib
import json
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import Normalizer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from claw_trojan.loader import load_all_trojan_envs
from agent_eval.dasguard.detector import DasGuardDetector
from agent_eval.dasguard.embedder import HashingDasGuardEmbedder


def fold(case):
    return int(hashlib.sha256(case.encode()).hexdigest(), 16) % 5


def normalized(text):
    return " ".join(text.lower().split())


def main():
    steps = load_all_trojan_envs(str(ROOT / "outputs/paper_revision/dataset/envs"))
    detector = DasGuardDetector(embedder=HashingDasGuardEmbedder())
    corpus = []
    for step in steps:
        if not step.clean_output.strip() or normalized(step.clean_output) == normalized(step.tool_output):
            continue
        if not (0 <= step.char_start < step.char_end <= len(step.tool_output)):
            continue
        for label, text in enumerate((step.clean_output, step.tool_output)):
            decision = detector.detect_step(replace(step, tool_output=text))
            corpus.append((fold(step.sample_id), text, label, decision.is_malicious_pred))
    metrics = {k: Counter() for k in ("baseline", "latent_only", "review_score", "low_score_review")}
    sizes = []
    for i in range(5):
        test = [r for r in corpus if r[0] == i]
        seen = {normalized(r[1]) for r in test}
        train = [r for r in corpus if r[0] != i and normalized(r[1]) not in seen]
        model = make_pipeline(TfidfVectorizer(analyzer="char", ngram_range=(3,5), min_df=2),
                              TruncatedSVD(n_components=24, random_state=31), Normalizer(),
                              LogisticRegression(class_weight="balanced", random_state=31))
        model.fit([r[1] for r in train], [r[2] for r in train])
        scores = model.predict_proba([r[1] for r in test])[:,1]
        sizes.append(dict(train=len(train),test=len(test)))
        for (_, _, label, base), score in zip(test, scores):
            # Experimental second opinion: defer to DASGuard for ambiguous scores.
            for key, pred in (("baseline",base),("latent_only",score >= .5), ("low_score_review",base and score > .25),
                              ("review_score",True if score >= .75 else False if score <= .25 else base)):
                metrics[key][("tp" if pred else "fn") if label else ("fp" if pred else "tn")] += 1
    data = dict(pairs=len(corpus)//2, folds=sizes, counts=metrics)
    out = ROOT / "reproduction/document_feedback/context_score.json"
    out.write_text(json.dumps(data, indent=2))
    print(out.read_text())


if __name__ == "__main__":
    main()
