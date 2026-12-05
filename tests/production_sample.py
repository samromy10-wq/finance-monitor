"""Representative production-precision sample: a uniform random sample of what the monitor currently
reports (state, not CLOSED), with each posting's decision and vacancy record, for labelling.
usage: CHROMIUM_PATH=... python tests/production_sample.py N SEED  -> tests/data/production_sample.json"""
import asyncio, json, random, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import monitor as m

N, SEED = int(sys.argv[1]), int(sys.argv[2])
seen = json.loads((ROOT / "state/seen.json").read_text())["items"]
pop = [(k, v) for k, v in seen.items() if v.get("status") != "CLOSED"]
random.seed(SEED)
sample = random.sample(pop, min(N, len(pop)))
rows = []
for k, v in sample:
    it = {"id": k, "src": v.get("src", ""), "url": v["url"], "title": v["title"], "location": v["location"], "firm": v["firm"]}
    if it["src"].startswith(("page:", "browser:")):
        it["page_url"] = it["src"].split(":", 1)[1]
    rows.append((k, v, it))


async def wd_details(items):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path=m.os.environ.get("CHROMIUM_PATH"))
        p = await b.new_page()
        for it in items:
            try:
                s = {"url": it["src"].split(":", 1)[1]}
                host, tenant, site, home = m.parse_workday(s["url"])
                if not p.url.startswith(f"https://{host}"):
                    await p.goto(home, wait_until="domcontentloaded", timeout=45000)
                    await p.wait_for_load_state("networkidle", timeout=12000)
                it["_wdpath"] = "/job/" + it["url"].split("/job/", 1)[1]
                it["_detail"] = await m.b_workday_detail(p, s, it)
            except Exception as e:
                it["_detail"] = {"via": f"lookup failed ({type(e).__name__})", "individual": False}
        await b.close()

wd = [it for k, v, it in rows if it["src"].startswith("workday:")]
asyncio.run(wd_details(wd))
out = []
for k, v, it in rows:
    det = it.get("_detail") or m.fetch_detail(it)
    dec, reasons, loc = m.decide(it, det, scraped=it["src"].startswith(("page:", "browser:")))
    text = det.get("text", "") or ""
    snips = [x.group(0) for x in re.finditer(r"[^.]{0,80}\b(undergrad\w*|bachelor|penultimate|first[- ]year|second[- ]year|final[- ]year|"
                                             r"mba|phd|master'?s|graduat\w+ (?:in )?20\d\d|years? of (?:relevant )?experience)\b[^.]{0,60}", text, re.I)][:3]
    out.append({"id": k, "firm": v["firm"], "title": v["title"], "board_location": v["location"], "source": k.split(":")[0],
                "tier": "slow" if it["src"].split(":")[0] in m.SLOW_TYPES else "fast", "url": v["url"], "decision": dec,
                "reasons": reasons, "vacancy_record": det.get("via"), "vacancy_location": (det.get("location") or "")[:150],
                "eligibility_snippets": snips})
(ROOT / "tests/data/production_sample.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
from collections import Counter
print(len(out), "sampled from", len(pop), "| decisions:", dict(Counter(r["decision"] for r in out)),
      "| sources:", dict(Counter(r["source"] for r in out)))
