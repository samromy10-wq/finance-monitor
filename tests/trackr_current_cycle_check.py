"""End-to-end coverage check against Trackr: programmes Trackr showed as opening in the current cycle
(Sep-Nov 2026, snapshot 1 Dec 2026). For each, is it in the monitor's state (found on the employer's board)?

Unlike the labelled sets (which test the classifier on titles we already fetched), this tests the whole
pipeline: is the firm watched, is its posting reachable, is it classified and kept by the UK filter.
usage: python tests/trackr_current_cycle_check.py
"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

# (firm on Trackr, keyword in title, note if it can't be found by any monitor)
CHECKS = [
    ("D.E. Shaw", "insight", "apply.deshaw.com programme page, not a job board"),
    ("Bending Spoons", "venture", "standalone microsite"),
    ("Bank of America", "spring insight", ""), ("Morgan Stanley", "spring insight", ""), ("Moelis", "spring insight", ""),
    ("Scotiabank", "summer|uplifted", ""), ("HSBC", "insight", ""), ("Citadel", "challenge|discover", "bot protection"),
    ("Fidelity International", "spring insight", ""), ("EY", "summer|discover", ""), ("PwC", "insight", ""),
    ("PA Consulting", "futures|women", ""), ("Five Rings", "connect", ""), ("Maven Securities", "spring", ""),
    ("GSA Capital", "insight", ""), ("Susquehanna", "discovery", "bot protection (403)"),
    ("Optiver", "futurefocus|kickstarter", "FutureFocus is an unlisted posting (direct link only)"),
    ("G-Research", "spring|quant|challenge", ""), ("Nomura", "insight|discover", ""), ("BlackRock", "spring insight", ""),
    ("Houlihan Lokey", "spring insight", ""), ("Point72", "spring insight|academy", ""), ("IMC", "intern|launchpad", ""),
    ("Jefferies", "spring week", ""), ("Piper Sandler", "spring week", ""),
]


def main():
    seen = json.loads((ROOT / "state/seen.json").read_text())["items"].values()
    found = 0
    for firm, kw, note in CHECKS:
        m = [v for v in seen if firm.lower() in v["firm"].lower() and re.search(kw, v["title"], re.I)]
        found += bool(m)
        print(f"{'FOUND  ' if m else 'MISSING'} {firm:24} {m[0]['title'][:60] if m else note}")
    print(f"\n{found}/{len(CHECKS)} current-cycle Trackr programmes are in the monitor ({found / len(CHECKS):.0%})")


if __name__ == "__main__":
    main()
