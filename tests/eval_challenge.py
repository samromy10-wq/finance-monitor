"""Positive-enriched challenge set: third-party-labelled open UK student programmes (simplytk, snapshot
1 Dec 2026; never used to tune the classifier) at firms inside the monitor's universe.
For each: is it in the monitor's state, and which route did it take (immediate alert / review digest /
wrongly rejected)? Misses are diagnosed.  usage: python tests/eval_challenge.py [--show]"""
import json, math, re, sys
from collections import Counter, defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import monitor as m

norm = lambda x: re.sub(r"[^a-z0-9]", "", x.lower().replace("&", "and").replace("the ", ""))
ALIASES = {"jpmorganchase": "jpmorgan", "boa": "bankofamerica", "rothschildandco": "rothschildandco"}
PTYPES = {"spring_week", "summer_internship", "off_cycle", "industrial_placement"}


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); w = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - w) / d), min(1.0, (c + w) / d))


def ats_of(url):
    h = url.lower()
    for k, v in (("myworkday", "Workday"), ("tal.net", "Oleeo"), ("oraclecloud", "Oracle"), ("greenhouse", "Greenhouse"),
                 ("grnh.se", "Greenhouse"), ("lever.co", "other ATS"), ("smartrecruiters", "other ATS"), ("ashbyhq", "other ATS"),
                 ("workable", "other ATS"), ("pinpointhq", "other ATS"), ("icims", "other ATS"), ("teamtailor", "other ATS"),
                 ("successfactors", "other ATS"), ("avature", "other ATS"), ("eightfold", "other ATS"), ("taleo", "other ATS")):
        if k in h:
            return v
    return "careers site / other"


LISTING_URL_RE = re.compile(r"/jobs/?\?|/jobs/?$|open-roles|/campus\?|/results\?|/search|jobboard/vacancy/\d+/adv/\?|"
                            r"\?(?:[^#]*&)?(?:jobFamilies|location|keyword|q|type|categories)=", re.I)


def individual(url):
    """Does the third-party entry link to one posting (vs a search/listing/programme page)?"""
    return not LISTING_URL_RE.search(url) and bool(re.search(r"/job/|/jobs/\d|/opp/\d|gh_jid=|/position|lever\.co/[^/]+/[0-9a-f-]{8}|"
                                                          r"smartrecruiters\.com/[^/]+/\d|ashbyhq\.com/[^/]+/[0-9a-f-]{8}|"
                                                          r"jobs/\d{5,}|/vacancy/[^/]+\d|requisition|/careers/job", url, re.I))


def ids_in(url):
    return set(re.findall(r"(?:R[-_]?\d{4,}|JR[-_]?\d{3,}|\d{5,})", url, re.I)) | {url.split("?")[0].rstrip("/").rsplit("/", 1)[-1].lower()}


def tokens(t):
    return {w for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) > 2 and w not in {"the", "and", "for", "with"}}


def main(show=False):
    firms = {norm(f["name"]): f for f in json.loads((ROOT / "firms.json").read_text())}
    for a, b in ALIASES.items():
        if b in firms:
            firms.setdefault(a, firms[b])
    seen = json.loads((ROOT / "state/seen.json").read_text())["items"]
    health = json.loads((ROOT / "state/health.json").read_text())
    dev = {norm(x) for x in json.loads((ROOT / "tests/data/dev_employers.json").read_text())}
    by_firm = defaultdict(list)
    for k, v in seen.items():
        by_firm[norm(v["firm"])].append((k, v))
    jobs = [j for j in json.loads((ROOT / "tests/data/simplytk_open_uk_2026-12-01.json").read_text()) if j["ptype"] in PTYPES]
    in_u = [j for j in jobs if norm(j["firm"]) in firms]
    out_u = Counter(j["firm"] for j in jobs if norm(j["firm"]) not in firms)
    rows = []
    for j in in_u:
        f = firms[norm(j["firm"])]
        cands = by_firm.get(norm(f["name"]), [])
        hit = None
        jid = ids_in(j["url"])
        for k, v in cands:
            if jid & ids_in(v.get("url", "")) - {""} and len(max(jid & ids_in(v.get("url", "")), key=len)) >= 5:
                hit = v; break
        if not hit:
            best = max(cands, key=lambda kv: len(tokens(j["title"]) & tokens(kv[1]["title"])) / max(1, len(tokens(j["title"]) | tokens(kv[1]["title"]))), default=None)
            if best:
                sc = len(tokens(j["title"]) & tokens(best[1]["title"])) / max(1, len(tokens(j["title"]) | tokens(best[1]["title"])))
                if sc >= 0.6:
                    hit = best[1]
        srcs = [s for s in f.get("sources", []) if not s.get("disabled")]
        tier = "fast" if any(m.tier_of(s).startswith("fast") for s in srcs) else ("slow" if srcs else "none")
        if hit and hit.get("status") != "CLOSED":
            route = {"CONFIRMED": "alert", "NEEDS_REVIEW": "review", "REJECTED": "rejected"}.get(hit.get("decision"), "undecided")
            why = "; ".join(hit.get("decision_reasons", []))
        else:
            route = "missed"
            hs = [health.get(m.source_key(s), {}) for s in srcs]
            if not srcs:
                why = "firm has no usable source"
            elif all(h.get("fails") for h in hs):
                why = "source failing/blocked: " + (hs[0].get("msg", "")[:50])
            elif not m.classify(j["title"]):
                why = "title not recognised by classifier"
            elif m.location_status(j["location"], j["title"]) == "non-uk":
                why = "location filter dropped it"
            elif ats_of(j["url"]) != "careers site / other" and not any(
                    re.sub(r"^www\.", "", re.sub(r"https?://", "", j["url"]).split("/")[0]).split(".")[0] in json.dumps(s).lower() for s in srcs):
                why = "posting is on a job board the monitor doesn't read for this firm"
            else:
                why = "not on the board/page the monitor reads (unlisted, other board, or slow-tier page)"
        rows.append(dict(j, route=route, why=why, ats=ats_of(j["url"]), tier=tier, dev=norm(j["firm"]) in dev,
                         kind="individual posting" if individual(j["url"]) else "programme/listing page"))
    lv_path = ROOT / "tests/data/challenge_liveness.json"
    lv = json.loads(lv_path.read_text()) if lv_path.exists() else {}
    for r in rows:
        if r["route"] in ("missed", "rejected"):
            r["liveness"] = lv.get(r["url"], {}).get("liveness", "not checked")
        else:
            r["liveness"] = "live (found by monitor)"
    found = [r for r in rows if r["route"] in ("alert", "review", "undecided")]
    def line(label, rs):
        n = len(rs); k = sum(r["route"] in ("alert", "review", "undecided") for r in rs)
        a = sum(r["route"] == "alert" for r in rs); lo, hi = wilson(k, n)
        return (f"  {label:30} n={n:4}  found {k:4} = {k / n if n else 0:6.1%} [95% CI {lo:.1%}–{hi:.1%}]  "
                f"immediate alert {a} · review {sum(r['route'] == 'review' for r in rs)} · undecided {sum(r['route'] == 'undecided' for r in rs)} "
                f"· wrongly rejected {sum(r['route'] == 'rejected' for r in rs)} · missed {sum(r['route'] == 'missed' for r in rs)}")
    print(f"simplytk open UK student programmes: {len(jobs)}; at firms in the monitor's universe: {len(in_u)}; "
          f"outside it: {sum(out_u.values())} at {len(out_u)} firms (top: {', '.join(f for f, _ in out_u.most_common(6))})")
    print(line("ALL (in universe)", rows))
    for kind in ("individual posting", "programme/listing page"):
        print(line(kind, [r for r in rows if r["kind"] == kind]))
    ind = [r for r in rows if r["kind"] == "individual posting"]
    if lv:
        verified = [r for r in ind if r["liveness"] not in ("gone", "unverifiable", "not checked")]
        listed = [r for r in verified if r["liveness"] != "unlisted"]
        print(f"  liveness of missed individual postings: {dict(Counter(r['liveness'] for r in ind if r['route'] in ('missed', 'rejected')))}")
        print(line("individual, verified live", verified))
        print(line("individual, live AND listed", listed))
        for key in ("ats", "tier"):
            for v in sorted({r[key] for r in listed}):
                print(line(f"  listed {key}={v}", [r for r in listed if r[key] == v]))
    print("  -- individual postings only (before liveness check) --")
    for key in ("ats", "tier"):
        for v in sorted({r[key] for r in ind}):
            print(line(f"  {key}={v}", [r for r in ind if r[key] == v]))
    print(line("employers NOT in dev sets", [r for r in rows if not r["dev"]]))
    for key in ("ats", "tier", "ptype"):
        for v in sorted({r[key] for r in rows}):
            print(line(f"{key}={v}", [r for r in rows if r[key] == v]))
    print("Miss reasons:", dict(Counter(r["why"].split(":")[0] for r in rows if r["route"] == "missed")))
    print("Wrongly rejected reasons:", dict(Counter(r["why"][:60] for r in rows if r["route"] == "rejected")))
    if show:
        for r in rows:
            if r["route"] in ("missed", "rejected"):
                print(f"  {r['route'].upper():8} [{r['ats']:9}] {r['firm'][:20]:20} {r['title'][:60]:60} | {r['why'][:70]}")
    return rows


if __name__ == "__main__":
    res = main("--show" in sys.argv)
    if "--save" in sys.argv:
        Path(sys.argv[sys.argv.index("--save") + 1]).write_text(json.dumps(res, indent=0, ensure_ascii=False))
