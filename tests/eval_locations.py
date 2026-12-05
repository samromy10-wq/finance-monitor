"""UK location filter against hand-labelled real location strings.

Truth 'uk' and 'ambiguous' must never be dropped (that would be a missed opportunity);
'non-uk' should be dropped (otherwise it's an irrelevant alert).
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import monitor as m

rows = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else "tests/labelled_locations.jsonl")]
dropped_uk, kept_foreign, n_uk, n_foreign = [], [], 0, 0
for r in rows:
    pred = m.location_status(r["location"], r["title"])
    if r["truth"] in ("uk", "ambiguous"):
        n_uk += 1
        if pred == "non-uk":
            dropped_uk.append((r, pred))
    else:
        n_foreign += 1
        if pred != "non-uk":
            kept_foreign.append((r, pred))
print(f"n={len(rows)}  UK/ambiguous kept: {n_uk-len(dropped_uk)}/{n_uk} ({1-len(dropped_uk)/n_uk:.1%})  "
      f"non-UK dropped: {n_foreign-len(kept_foreign)}/{n_foreign} ({1-len(kept_foreign)/n_foreign:.1%})")
for r, p in dropped_uk:
    print("  WRONGLY DROPPED:", r["location"][:70] or "(title) " + r["title"][:60])
for r, p in kept_foreign:
    print("  WRONGLY KEPT   :", p, "|", r["location"][:70] or "(title) " + r["title"][:60])
sys.exit(1 if dropped_uk else 0)
