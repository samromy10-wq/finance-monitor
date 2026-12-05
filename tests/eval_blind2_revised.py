"""Revised blind-set-2 result: run the full vacancy-level decision (live vacancy lookup) on every blind-set-2
posting the classifier+location stage would alert on. NOTE: the decision layer was designed after seeing
blind set 2's failure categories (location-less Oleeo rows, Master's-only), so this is NOT an independent
test; the first-pass result (tests/blind2_first_pass_results.json) remains the independent number.
usage: CHROMIUM_PATH=... python tests/eval_blind2_revised.py"""
import asyncio, json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import monitor as m

items = json.loads((ROOT / "tests/data/blind2_items.json").read_text())
labels = [json.loads(l) for l in open(ROOT / "tests/labelled_blind2_e2e.jsonl")]
rows = []
for it, lab in zip(items, labels):
    scraped = lab["source"] == "scraped_page"
    p = m.looks_like_programme(it["title"]) if scraped else m.classify(it["title"]) is not None
    if p and m.location_status(it.get("location") or "", it["title"]) != "non-uk":
        truth = lab["programme"] and lab["uk"] in ("yes", "unclear") and lab["undergrad"] in ("yes", "unclear")
        iid = it.get("id") or "page:raw"
        x = {"id": iid, "url": it.get("url", ""), "title": it["title"], "location": it.get("location") or "", "firm": it["firm"]}
        kind = iid.split(":")[0]
        x["src"] = ({"gh": "greenhouse", "sr": "smartrecruiters", "wd": "workday", "oracle": "oracle"}.get(kind, kind) + ":" +
                    iid.split(":")[1]) if iid.count(":") >= 1 else ""
        rows.append((x, truth, scraped))


async def wd(rs):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path=m.os.environ.get("CHROMIUM_PATH")); p = await b.new_page()
        for x, _, _ in rs:
            if "myworkdayjobs" in x["url"] and "/job/" in x["url"]:
                try:
                    site_url = x["url"].split("/job/")[0].replace("/en-US", "")
                    host, tenant, site, home = m.parse_workday(site_url)
                    await p.goto(home, wait_until="domcontentloaded", timeout=45000)
                    await p.wait_for_load_state("networkidle", timeout=12000)
                    x["_wdpath"] = "/job/" + x["url"].split("/job/", 1)[1]
                    x["_detail"] = await m.b_workday_detail(p, {"url": site_url}, x)
                except Exception as e:
                    x["_detail"] = {"via": f"lookup failed ({type(e).__name__})", "individual": False}
        await b.close()

asyncio.run(wd(rows))
out = []
for x, truth, scraped in rows:
    det = x.get("_detail") or m.fetch_detail(x)
    dec, reasons, loc = m.decide(x, det, scraped)
    out.append({"title": x["title"], "firm": x["firm"], "truth": truth, "decision": dec, "reasons": reasons, "via": det.get("via")})
conf = [o for o in out if o["decision"] == "CONFIRMED"]
k = sum(o["truth"] for o in conf); n = len(conf)
z = 1.96; ph = k / n if n else 0
lo = (ph + z*z/(2*n) - z*math.sqrt(ph*(1-ph)/n + z*z/(4*n*n))) / (1 + z*z/n) if n else 0
print(f"blind set 2 - alerts before decision layer: {len(out)} (alert-worthy {sum(o['truth'] for o in out)})")
print(f"  CONFIRMED (immediate): {n}, relevant {k} -> precision {ph:.1%} (95% CI lower {lo:.1%})")
print(f"  NEEDS_REVIEW: {sum(o['decision'] == 'NEEDS_REVIEW' for o in out)} (relevant {sum(o['truth'] for o in out if o['decision'] == 'NEEDS_REVIEW')})")
print(f"  REJECTED: {sum(o['decision'] == 'REJECTED' for o in out)} (relevant, i.e. wrongly rejected: {sum(o['truth'] for o in out if o['decision'] == 'REJECTED')})")
for o in out:
    print(f"   {o['decision']:12} truth={o['truth']!s:5} {o['firm'][:16]:16} {o['title'][:60]:60} | {o['via']} | {'; '.join(o['reasons'])[:60]}")
(ROOT / "tests/blind2_revised_results.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
