"""7-day operational certification: independent recall + detection speed against a third-party tracker.

For every UK student programme simplytk first listed AFTER --since (so it can't have influenced tuning),
at firms inside the monitor's universe: did the monitor detect it, and how much earlier/later?
usage: python tests/live_compare.py --since 2026-12-02T00:00:00+00:00   (run against the deployed repo's state/)"""
import argparse, json, re, sys, time, datetime as dt
from pathlib import Path
import requests
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests"))
from eval_challenge import norm, tokens, ids_in, wilson, ats_of

ap = argparse.ArgumentParser(); ap.add_argument("--since", required=True); a = ap.parse_args()
since = dt.datetime.fromisoformat(a.since)
jobs = []
for page in range(1, 40):
    t = requests.get(f"https://simplytk.com/internship-tracker?page={page}", headers={"User-Agent": "Mozilla/5.0"}, timeout=30).text
    got = re.findall(r'company_id:"[^"]+",external_id:(?:"[^"]*"|null),title:"((?:[^"\\]|\\.)*)",normalised_title:"[^"]*",'
                     r'programme_type:"([a-z_]+)",division:(?:"[^"]*"|null),location:(?:"((?:[^"\\]|\\.)*)"|null),deadline:'
                     r'(?:"[^"]*"|null),apply_url:"((?:[^"\\]|\\.)*)",status:"(\w+)",first_seen_at:"([^"]+)"', t)
    if not got:
        break
    for mm in re.finditer(r'first_seen_at:"([^"]+)"', t):
        pass
    for g in got:
        i = t.find(g[3].replace("/", "\\u002F")) if "\\u002F" in t else t.find(g[3])
        nm = re.search(r'name:"([^"]+)"', t[i:i + 3000]) if i >= 0 else None
        jobs.append({"title": g[0], "ptype": g[1], "location": g[2], "url": g[3], "first_seen": g[5],
                     "firm": nm.group(1) if nm else ""})
    time.sleep(0.5)
firms = {norm(f["name"]) for f in json.loads((ROOT / "firms.json").read_text())}
seen = json.loads((ROOT / "state/seen.json").read_text())["items"].values()
new = [j for j in jobs if norm(j["firm"]) in firms and j["ptype"] in ("spring_week", "summer_internship", "off_cycle", "industrial_placement")
       and dt.datetime.fromisoformat(j["first_seen"]) >= since]
rows = []
for j in new:
    hit = None
    for v in seen:
        if ids_in(j["url"]) & ids_in(v.get("url", "")) - {""} or \
                len(tokens(j["title"]) & tokens(v["title"])) / max(1, len(tokens(j["title"]) | tokens(v["title"]))) >= 0.7:
            hit = v; break
    lead = None
    if hit and not hit.get("baseline"):
        lead = (dt.datetime.fromisoformat(j["first_seen"]) - dt.datetime.fromisoformat(hit["first_seen"])).total_seconds() / 60
    rows.append({"title": j["title"], "ats": ats_of(j["url"]), "found": bool(hit), "decision": (hit or {}).get("decision"),
                 "monitor_lead_minutes": lead})
k = sum(r["found"] for r in rows); lo, hi = wilson(k, len(rows))
print(f"new third-party listings since {a.since}: {len(rows)}; detected by monitor: {k} ({k / max(1, len(rows)):.1%}, 95% CI {lo:.1%}-{hi:.1%})")
leads = sorted(r["monitor_lead_minutes"] for r in rows if r["monitor_lead_minutes"] is not None)
if leads:
    print(f"monitor detected first in {sum(x > 0 for x in leads)}/{len(leads)}; median lead {leads[len(leads) // 2]:.0f} min")
