"""Precision / recall of the programme classifier against hand-labelled postings.

usage: python tests/eval_classifier.py tests/labelled_titles_dev.jsonl [--show]
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import monitor as m


def predict(row):
    if row["source"] == "scraped_page":
        return m.looks_like_programme(row["title"])
    return m.classify(row["title"]) is not None


def evaluate(path, show=False):
    rows = [json.loads(l) for l in open(path) if l.strip()]
    tp = fp = fn = tn = 0
    errs = []
    for r in rows:
        p = predict(r)
        if p and r["relevant"]: tp += 1
        elif p and not r["relevant"]: fp += 1; errs.append(("FALSE ALERT", r))
        elif not p and r["relevant"]: fn += 1; errs.append(("MISSED", r))
        else: tn += 1
    prec = tp / (tp + fp) if tp + fp else 1.0
    rec = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0
    fpr = fp / (fp + tn) if fp + tn else 0
    fnr = fn / (fn + tp) if fn + tp else 0
    print(f"{path}: n={len(rows)}  TP={tp} FP={fp} FN={fn} TN={tn}  precision={prec:.1%}  recall={rec:.1%}  "
          f"F1={f1:.1%}  false-positive rate={fpr:.1%}  false-negative rate={fnr:.1%}")
    for src in sorted({r['source'] for r in rows}):
        sub = [r for r in rows if r["source"] == src]
        t = sum(1 for r in sub if predict(r) and r["relevant"]); f = sum(1 for r in sub if predict(r) and not r["relevant"])
        n = sum(1 for r in sub if not predict(r) and r["relevant"])
        print(f"   {src:15} n={len(sub):3}  precision={(t/(t+f) if t+f else 1):.0%}  recall={(t/(t+n) if t+n else 1):.0%}")
    if show:
        for kind, r in errs:
            print(f"  {kind:11} [{r['source']}] {r['title'][:100]}")
    return prec, rec


if __name__ == "__main__":
    evaluate(sys.argv[1], "--show" in sys.argv)
