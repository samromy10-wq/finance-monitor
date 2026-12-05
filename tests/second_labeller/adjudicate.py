import csv, json
from collections import Counter
from pathlib import Path
H = Path(__file__).resolve().parent
T = H.parent


def kappa(a, b):
    n = len(a); po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b); pe = sum(ca[k] * cb[k] for k in set(a) | set(b)) / (n * n)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


yn = lambda v: {"true": "yes", "false": "no", True: "yes", False: "no", "y": "yes", "n": "no", "u": "unclear"}.get(v, str(v).strip().lower())
for name, f in {"blind2": "labelled_blind2_e2e.jsonl", "blind1": "labelled_blind_e2e.jsonl", "heldout": "labelled_titles_heldout.jsonl"}.items():
    p = H / f"to_label_{name}.csv"
    if not p.exists():
        continue
    first = [json.loads(l) for l in open(T / f)]
    second = list(csv.DictReader(open(p)))
    done = [(a, b) for a, b in zip(first, second) if b.get("programme")]
    if not done:
        print(name, ": not labelled yet"); continue
    for field, key in (("programme", "programme" if "programme" in first[0] else "relevant"), ("uk", "uk"), ("undergrad", "undergrad")):
        pairs = [(yn(a.get(key, "")), yn(b[field])) for a, b in done if b.get(field)]
        if pairs:
            print(f"{name} {field}: n={len(pairs)} agreement={sum(x == y for x, y in pairs) / len(pairs):.1%} "
                  f"kappa={kappa([x for x, _ in pairs], [y for _, y in pairs]):.2f}")
    for a, b in done:
        k = "programme" if "programme" in a else "relevant"
        if yn(a[k]) != yn(b["programme"]):
            print(f"   DISAGREE row {b['row']}: {a['title'][:70]} | first={yn(a[k])} second={yn(b['programme'])}")
