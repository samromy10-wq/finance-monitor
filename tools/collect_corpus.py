"""Collect raw (unfiltered) postings from live sources to build a labelled test set."""
import asyncio, json, random, sys, concurrent.futures as cf
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import monitor as m

firms = json.loads(m.FIRMS_FILE.read_text())
EXCLUDE = set(json.loads(Path(sys.argv[2]).read_text())) if len(sys.argv) > 2 else set()   # employer-disjoint sets
N_WD = int(sys.argv[3]) if len(sys.argv) > 3 else 40
firms = [f for f in firms if f["name"] not in EXCLUDE]
req, wd = [], []
for f in firms:
    for s in f["sources"]:
        if s.get("disabled"):
            continue
        if s["type"] in ("greenhouse", "lever", "smartrecruiters", "ashby", "oracle", "oleeo", "pinpoint", "icims",
                         "teamtailor", "workable", "recruitee", "bamboohr"):
            req.append((f["name"], s))
        elif s["type"] == "workday":
            wd.append((f["name"], s))
raw = []
def run(job):
    try:
        return [(dict(i, ats=job[1]["type"])) for i in m.REQ_ADAPTERS[job[1]["type"]](*job)]
    except Exception:
        return []
with cf.ThreadPoolExecutor(16) as ex:
    for r in ex.map(run, req):
        raw += r
random.seed(7)
async def wdrun():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path=m.os.environ.get("CHROMIUM_PATH"))
        p = await b.new_page()
        for firm, s in random.sample(wd, min(N_WD, len(wd))):
            try:
                raw.extend(dict(i, ats="workday") for i in await m.b_workday(p, firm, s))
            except Exception:
                pass
        await b.close()
asyncio.run(wdrun())
for i in raw:
    i.pop("_wdpath", None)
out = Path(sys.argv[1])
out.write_text(json.dumps(raw, ensure_ascii=False))
print(len(raw), "raw postings")
