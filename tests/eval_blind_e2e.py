"""Blind, employer-disjoint, end-to-end evaluation (536 postings, 192 employers not used in any
earlier labelled set; labelled before the classifier was run on them).

Stage 1  programme detection     (is it a student programme?)
Stage 2  location                (3x3 confusion matrix: UK / non-UK / unclear)
Stage 3  END-TO-END alert        (alert-worthy = programme AND UK-or-unclear AND undergrad-or-unclear)

usage: python tests/eval_blind_e2e.py [--show]
"""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import monitor as m

DATA = next((a for a in sys.argv[1:] if a.endswith(".jsonl")), "tests/labelled_blind_e2e.jsonl")
ROWS = [json.loads(l) for l in open(ROOT / DATA)]


def prog_pred(r):
    return m.looks_like_programme(r["title"]) if r["source"] == "scraped_page" else m.classify(r["title"]) is not None


def metrics(pairs):
    tp = sum(p and t for p, t in pairs); fp = sum(p and not t for p, t in pairs)
    fn = sum(t and not p for p, t in pairs); tn = sum(not p and not t for p, t in pairs)
    prec = tp / (tp + fp) if tp + fp else 1.0; rec = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return dict(n=len(pairs), TP=tp, FP=fp, FN=fn, TN=tn, precision=prec, recall=rec, F1=f1,
                FPR=fp / (fp + tn) if fp + tn else 0.0, FNR=fn / (fn + tp) if fn + tp else 0.0)


def fmt(d):
    return (f"n={d['n']:3}  TP={d['TP']:3} FP={d['FP']:2} FN={d['FN']:2} TN={d['TN']:3}  precision={d['precision']:.1%}  "
            f"recall={d['recall']:.1%}  F1={d['F1']:.1%}  FPR={d['FPR']:.1%}  FNR={d['FNR']:.1%}")


def main(show=False):
    out = {}
    # Stage 1
    s1 = [(prog_pred(r), r["programme"]) for r in ROWS]
    out["stage1"] = metrics(s1)
    print("STAGE 1  programme detection      ", fmt(out["stage1"]))
    # Stage 2
    cm = Counter()
    for r in ROWS:
        if r["programme"]:
            pred = m.location_status(r["location"], r["title"])
            cm[({"yes": "uk", "no": "non-uk", "unclear": "unclear"}[r["uk"]],
                {"uk": "uk", "non-uk": "non-uk", "unknown": "unclear"}[pred])] += 1
    print("STAGE 2  location (programmes only)  rows = truth, columns = predicted")
    print(f"           {'uk':>8}{'non-uk':>8}{'unclear':>9}")
    for t in ("uk", "non-uk", "unclear"):
        print(f"  {t:>8} " + "".join(f"{cm[(t, p)]:>8}" for p in ("uk", "non-uk")) + f"{cm[(t, 'unclear')]:>9}")
    dropped = cm[("uk", "non-uk")] + cm[("unclear", "non-uk")]
    print(f"  UK/unclear wrongly dropped: {dropped}   non-UK wrongly kept: {cm[('non-uk', 'uk')] + cm[('non-uk', 'unclear')]}")
    out["stage2_cm"] = {f"{a}->{b}": v for (a, b), v in cm.items()}
    # Stage 3
    def truth(r):
        return r["programme"] and r["uk"] in ("yes", "unclear") and r["undergrad"] in ("yes", "unclear")
    def pred(r):
        return prog_pred(r) and m.location_status(r["location"], r["title"]) != "non-uk"
    s3 = [(pred(r), truth(r)) for r in ROWS]
    out["stage3"] = metrics(s3)
    print("STAGE 3  END-TO-END alert          ", fmt(out["stage3"]))
    by = defaultdict(list)
    for r, pr in zip(ROWS, s3):
        by[r["source"]].append(pr)
    for src in sorted(by):
        print(f"   {src:15}", fmt(metrics(by[src])))
    if show:
        for r, (p, t) in zip(ROWS, s3):
            if p != t:
                print(f"  {'FALSE ALERT' if p else 'MISSED':11} [{r['source']}] {r['title'][:80]} | {r['location'][:30]} "
                      f"| prog={r['programme']} uk={r['uk']} ug={r['undergrad']}")
    return out


if __name__ == "__main__":
    res = main("--show" in sys.argv)
    if "--save" in sys.argv:
        Path(sys.argv[sys.argv.index("--save") + 1]).write_text(json.dumps(res, indent=1))
