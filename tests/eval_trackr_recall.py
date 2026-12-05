"""Independent recall benchmark: every programme Trackr lists in its UK Finance Spring Week, Summer,
Off-Cycle, Industrial Placement and Events tabs is a relevant opportunity labelled by a third party.
Measures how many of those programme names the classifier recognises.

usage: python tests/eval_trackr_recall.py [--show]
"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import monitor as m

TABS = ["Spring Weeks", "Summer Internships", "Off-Cycle Internships", "Industrial Placements", "Events"]


def programme_name(firm, rowtext):
    t = rowtext.strip()
    if t.startswith(firm):
        t = t[len(firm):]
    # the row continues with dates / process columns: cut at the first date-like token
    t = re.split(r"\s\d{2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{2}\b", t)[0]
    t = re.sub(r"\s\d{1,2}$", "", t.strip())            # trailing "3" = number of variants
    t = re.sub(r"\s(Women|Black Heritage|Black/Women.*|Social Mobility|Female|LGBTQ\+?)$", "", t)
    return t.strip()


def main(show=False):
    rows = json.load(open(ROOT / "tools/data/trackr_rows_2026-12-01.json"))
    total = hit = 0
    misses = []
    for tab in TABS:
        th = tt = 0
        for firm, _slug, _url, txt in rows[tab]:
            name = programme_name(firm, txt)
            if not name:
                continue
            ok = m.classify(name) is not None
            tt += 1; th += ok
            if not ok:
                misses.append((tab, firm, name))
        print(f"  {tab:22} {th}/{tt}  ({th / tt:.1%})")
        total += tt; hit += th
    print(f"Trackr programme-name recall: {hit}/{total} ({hit / total:.1%})")
    if show:
        for tab, firm, name in misses:
            print(f"  MISSED [{tab[:10]}] {firm[:22]:22} | {name[:80]}")
    return hit / total


if __name__ == "__main__":
    main("--show" in sys.argv)
