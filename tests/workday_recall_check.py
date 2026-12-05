"""Exhaustive check of the Workday search strategy: crawl EVERY posting on a board (no search term)
and compare the matching UK programmes with what the monitor's keyword searches return.

usage: CHROMIUM_PATH=... python tests/workday_recall_check.py <workday url> [...]
"""
import asyncio, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import monitor as m
from playwright.async_api import async_playwright


async def crawl_all(page, url):
    host, tenant, site, home = m.parse_workday(url)
    await page.goto(home, wait_until="domcontentloaded")
    await page.wait_for_load_state("networkidle")
    out, off, total = {}, 0, 1
    while off < total and off < 5000:
        d = await page.evaluate("""async ([api, off]) => { const r = await fetch(api, {method:'POST',
            headers:{'Content-Type':'application/json','Accept':'application/json'},
            body: JSON.stringify({appliedFacets:{}, limit:20, offset:off, searchText:''})}); return r.json(); }""",
                                [f"/wday/cxs/{tenant}/{site}/jobs", off])
        total = d.get("total") or total if off == 0 else total
        for j in d.get("jobPostings") or []:
            if j.get("externalPath"):
                out[j["externalPath"].rsplit("/", 1)[-1]] = j
        if not d.get("jobPostings"):
            break
        off += 20
    return out, total


async def main(urls):
    ok = True
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path=m.os.environ.get("CHROMIUM_PATH"))
        p = await b.new_page()
        for url in urls:
            allj, total = await crawl_all(p, url)
            truth = {k for k, j in allj.items() if m.classify(j.get("title", "")) and
                     m.location_status(j.get("locationsText", ""), j.get("title", "")) != "non-uk"}
            found = {i["id"].rsplit(":", 1)[-1] for i in await m.b_workday(p, "x", {"url": url})
                     if m.classify(i["title"]) and m.location_status(i["location"], i["title"]) != "non-uk"}
            missed = truth - found
            print(f"{url}\n   board size {len(allj)}/{total} | matching UK programmes on board: {len(truth)} | "
                  f"found by monitor search: {len(truth & found)} | missed: {len(missed)}")
            for k in missed:
                print("     MISSED:", allj[k]["title"], "|", allj[k].get("locationsText"))
            ok &= not missed
        await b.close()
    return ok

if __name__ == "__main__":
    sys.exit(0 if asyncio.run(main(sys.argv[1:])) else 1)
