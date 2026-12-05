"""Add job-board feeds discovered from third-party apply links (simplytk, Trackr) to firms that lack them.
Each new feed is validated with one fetch (requests-based types); Workday feeds are added and validated
by the next monitor run (they show in STATUS.md if they fail)."""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
import monitor as m
from ats_detect import detect

norm = lambda x: re.sub(r"[^a-z0-9]", "", x.lower().replace("&", "and"))
firms = json.loads((ROOT / "firms.json").read_text())
byn = {norm(f["name"]): f for f in firms}
urls = {}
for j in json.loads((ROOT / "tests/data/simplytk_open_uk_2026-12-01.json").read_text()):
    urls.setdefault(norm(j["firm"]), set()).add(j["url"])
for tab, rows in json.loads((ROOT / "tools/data/trackr_rows_2026-12-01.json").read_text()).items():
    for name, _slug, url, _t in rows:
        if url:
            urls.setdefault(norm(name), set()).add(url)
added = []
for k, us in urls.items():
    f = byn.get(k)
    if not f:
        continue
    have = {m.source_key(s).lower() for s in f["sources"]}
    for u in us:
        for s in detect(u):
            if s["type"] in ("browser", "eightfold_host"):
                continue
            key = m.source_key(s).lower()
            if key in have:
                continue
            ok = True
            if s["type"] in m.REQ_ADAPTERS:
                try:
                    m.REQ_ADAPTERS[s["type"]](f["name"], dict(s))
                except Exception as e:
                    ok = False
            if ok:
                s["added_from"] = "third-party apply link"
                f["sources"].append(s); have.add(key); added.append((f["name"], key))
(ROOT / "firms.json").write_text(json.dumps(firms, indent=1, ensure_ascii=False))
print(len(added), "feeds added:")
for a in added:
    print("  ", a[0], "|", a[1][:90])
