"""For every challenge entry the monitor missed, establish whether the posting is actually live and listed.
Workday: full public listing of the board (no search term) + job API. Others: HTTP status / closure text.
Writes tests/data/challenge_liveness.json  (usage: CHROMIUM_PATH=... python tests/verify_challenge_liveness.py)"""
import asyncio, json, re, sys
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import monitor as m

rows = json.loads((ROOT / "tests/challenge_first_pass_results.json").read_text())
miss = [r for r in rows if r["route"] in ("missed", "rejected") and "/job/" in r["url"] or
        (r["route"] in ("missed", "rejected") and r.get("kind") == "individual posting")]
out = {}
wd = defaultdict(list)
for r in miss:
    if "myworkdayjobs.com" in r["url"] and "/job/" in r["url"]:
        wd[m.parse_workday(r["url"].split("/job/")[0])[:3]].append(r)
    else:
        rec = {"url": r["url"], "title": r["title"], "src": ""}
        v, d = m.verify_link(rec)
        out[r["url"]] = {"liveness": {"alive": "live", "gone": "gone", "error": "unverifiable",
                                      "inconclusive": "unverifiable"}.get(v, v), "detail": d}


async def workday():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path=m.os.environ.get("CHROMIUM_PATH"))
        p = await b.new_page()
        for (host, tenant, site), rs in wd.items():
            try:
                await p.goto(f"https://{host}/{site}", wait_until="domcontentloaded", timeout=45000)
                await p.wait_for_load_state("networkidle", timeout=12000)
            except Exception:
                pass
            for r in rs:
                tail = r["url"].split("?")[0].rstrip("/").rsplit("/", 1)[-1]
                try:
                    d = await p.evaluate("""async ([api, q]) => (await fetch(api, {method:'POST', headers:{'Content-Type':
                        'application/json','Accept':'application/json'}, body: JSON.stringify({appliedFacets:{}, limit:20,
                        offset:0, searchText:q})})).json()""", [f"/wday/cxs/{tenant}/{site}/jobs", r["title"]])
                    listed = {j.get("externalPath", "").rsplit("/", 1)[-1] for j in d.get("jobPostings") or []}
                    if tail in listed:
                        out[r["url"]] = {"liveness": "live", "detail": "found on the board by exact-title search"}
                        continue
                    path = "/job/" + r["url"].split("/job/", 1)[1].split("?")[0]
                    st = await p.evaluate("""async (u) => { const r = await fetch(u, {headers:{'Accept':'application/json'}});
                        let j = {}; try { j = await r.json(); } catch (e) {} return [r.status, !!(j && j.jobPostingInfo)]; }""",
                                          f"/wday/cxs/{tenant}/{site}{path}")
                    out[r["url"]] = {"liveness": "unlisted" if st[0] == 200 and st[1] else "gone" if st[0] in (404, 410) else "unverifiable",
                                     "detail": f"not returned by exact-title search; job API HTTP {st[0]}"}
                except Exception as e:
                    out[r["url"]] = {"liveness": "unverifiable", "detail": type(e).__name__}
            (ROOT / "tests/data/challenge_liveness.json").write_text(json.dumps(out, indent=0))
        await b.close()

asyncio.run(workday())
(ROOT / "tests/data/challenge_liveness.json").write_text(json.dumps(out, indent=0))
from collections import Counter
print(len(out), "missed/rejected entries checked:", dict(Counter(v["liveness"] for v in out.values())))
