"""Production precision: uniform random sample of what the monitor reports (tests/data/production_sample.json),
hand-labelled 'relevant' (student programme, UK or unclear, open to undergraduates). The sample's
decisions are FROZEN at sampling time (first pass). usage: python tests/eval_production.py [--recompute]"""
import json, math, sys
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); w = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - w) / d), min(1.0, (c + w) / d))


rows = json.loads((ROOT / "tests/data/production_sample.json").read_text())
if "--recompute" in sys.argv:                       # re-decide with the CURRENT code (not independent)
    import monitor as m
    for r in rows:
        it = {"title": r["title"], "location": r["board_location"]}
        det = {"location": r["vacancy_location"], "individual": r["vacancy_record"] not in ("careers page", "none")
               and not str(r["vacancy_record"]).startswith("lookup failed"),
               "text": " ".join(r["eligibility_snippets"])}
        r["decision"] = m.decide(it, det, scraped=r["source"] in ("page", "browser"))[0]


def show(label, rs):
    n = len(rs); k = sum(r["relevant"] for r in rs); lo, hi = wilson(k, n)
    return f"  {label:34} n={n:3}  relevant {k:3} = {k / n if n else 0:6.1%} [95% CI {lo:.1%}–{hi:.1%}]"


print(f"sample n={len(rows)} | decisions {dict(Counter(r['decision'] for r in rows))} | relevant {sum(r['relevant'] for r in rows)}")
print(show("CONFIRMED (immediate alerts) = precision", [r for r in rows if r["decision"] == "CONFIRMED"]))
print(show("NEEDS_REVIEW (digest)", [r for r in rows if r["decision"] == "NEEDS_REVIEW"]))
rej = [r for r in rows if r["decision"] == "REJECTED"]
print(show("REJECTED (should be ~0% relevant)", rej))
conf = [r for r in rows if r["decision"] == "CONFIRMED"]
tp = sum(r["relevant"] for r in conf); fp = len(conf) - tp
fn_review = sum(r["relevant"] for r in rows if r["decision"] == "NEEDS_REVIEW")
fn_rej = sum(r["relevant"] for r in rej)
print(f"  confusion (immediate-alert view): TP={tp} FP={fp} | relevant routed to review={fn_review} | relevant wrongly rejected={fn_rej}"
      f" | TN (not relevant, not alerted)={sum(not r['relevant'] for r in rows if r['decision'] != 'CONFIRMED')}")
for key in ("source", "tier"):
    for v in sorted({r[key] for r in rows}):
        print(show(f"CONFIRMED {key}={v}", [r for r in conf if r[key] == v]))
if "--show" in sys.argv:
    for r in rows:
        if (r["decision"] == "CONFIRMED") != r["relevant"] and r["decision"] != "NEEDS_REVIEW":
            print(f"   {r['decision']:9} relevant={r['relevant']!s:5} {r['firm'][:18]:18} {r['title'][:60]:60} | B:{r['board_location'][:30]}")
