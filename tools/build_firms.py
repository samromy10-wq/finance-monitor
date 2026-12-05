"""Build firms.json from collected firm lists + careers sites.

Step 1: detect ATS feeds from known URLs.
Step 2: for firms with none, fetch their careers page(s) and look for ATS links in the HTML.
Step 3: fall back to watching the careers page itself.
Manual overrides in tools/manual_firms.json always win.
"""
import concurrent.futures as cf, html, json, re, sys
from pathlib import Path
from urllib.parse import urljoin, urlparse
import requests
sys.path.insert(0, str(Path(__file__).parent))
from ats_detect import detect

D = Path(__file__).parent / "data"
OUT = Path(__file__).parent.parent / "firms.json"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
S = requests.Session(); S.headers.update({"User-Agent": UA, "Accept-Language": "en-GB"})
JUNK = re.compile(r"linkedin|twitter|x\.com|facebook|instagram|youtube|tiktok|glassdoor|google|apple\.com/app|"
                  r"jobtestprep|the-trackr|simplytk|uptree|brightnetwork|targetjobs|ratemyplacement|gradcracker|"
                  r"prospects\.ac|indeed|wikipedia|bloomberg\.com/(?!careers)", re.I)
CAREER_LINK = re.compile(r"career|job|vacanc|graduate|early|student|intern|join|opportunit|programme|campus|talent", re.I)

norm = lambda x: re.sub(r"[^a-z0-9]", "", html.unescape(x).lower().replace("&", "and"))


def collect():
    firms = {}
    tk = json.loads((D / "trackr_firms.json").read_text())
    car = json.loads((D / "trackr_careers.json").read_text())
    for slug, f in tk.items():
        c = car.get(slug, {})
        urls = list(f.get("urls", [])) + list(f.get("resolved", []))
        ext = [u for u in c.get("ext", []) if not JUNK.search(u)]
        firms[norm(f["name"])] = {"name": f["name"], "urls": urls + ext, "careers": c.get("careers", ""),
                                  "origin": "trackr", "tabs": f.get("tabs", [])}
    KEEP = {"asset_management", "investment_banking", "quant_trading", "consulting", "professional_services"}
    for slug, f in json.loads((D / "stk_extra.json").read_text()).items():
        if f.get("sector") not in KEEP:
            continue
        if f.get("careers_page"):
            f["links"] = [f["careers_page"]] + f["links"]
        name = html.unescape(re.sub(r"\s+spring week.*$", "", f["name"], flags=re.I)).strip()
        k = norm(name)
        if k in firms:
            firms[k]["urls"] += f["links"]
            continue
        links = [u for u in f["links"] if not JUNK.search(u)]
        careers = next((u for u in links if re.search(r"career|join|early|graduate|student", u, re.I)
                        and not detect(u)), links[0] if links else "")
        firms[k] = {"name": name, "urls": links, "careers": careers, "origin": "extra", "tabs": []}
    return firms


def fetch(url):
    try:
        r = S.get(url, timeout=20, allow_redirects=True)
        return r.url, r.text if r.ok else ""
    except Exception:
        return url, ""


def resolve(f):
    try:
        return _resolve(f)
    except Exception as e:
        print("resolve error", f["name"], e)
        return f, []


SNIFFED = json.loads((D / "sniffed.json").read_text()) if (D / "sniffed.json").exists() else {}


def _resolve(f):
    srcs = [dict(x) for x in SNIFFED.get(f["name"], [])]
    for u in f["urls"] + [f["careers"]]:
        if u:
            srcs += detect(u)
    tried = []
    if not [s for s in srcs if s["type"] != "browser"] and f["careers"]:
        final, body = fetch(f["careers"])
        tried.append(final)
        srcs += detect(final) + detect(body)
        if not srcs and body:
            # one level deeper: early-careers / jobs links on the careers page
            links = []
            for h, t in re.findall(r"<a\b[^>]*href=[\"']([^\"'#]+)[\"'][^>]*>(.*?)</a>", body, re.S | re.I):
                try:
                    full = urljoin(final, html.unescape(h))
                except ValueError:
                    continue
                txt = re.sub(r"<[^>]+>", " ", t)
                if full.startswith("http") and not JUNK.search(full) and CAREER_LINK.search(full + " " + txt):
                    links.append(full)
            for l in list(dict.fromkeys(links))[:6]:
                fu, b2 = fetch(l)
                tried.append(fu)
                srcs += detect(fu) + detect(b2)
                if srcs:
                    break
        f["_careers_html_len"] = len(body)
        f["_careers_final"] = final
    return f, srcs


def dedupe(srcs):
    out, seen = [], set()
    for s in srcs:
        k = json.dumps({k: str(v).lower() for k, v in s.items() if k != "via"}, sort_keys=True)
        if k not in seen:
            seen.add(k); out.append(s)
    return out


def main():
    firms = collect()
    print("firms:", len(firms))
    out = []
    with cf.ThreadPoolExecutor(16) as ex:
        for f, srcs in ex.map(resolve, firms.values()):
            srcs = dedupe([s for s in srcs if s["type"] != "eightfold_host"])
            if not [s for s in srcs if s["type"] != "browser" or s.get("via")] and f["careers"]:
                use_browser = f.get("_careers_html_len", 0) < 4000
                srcs.append({"type": "browser" if use_browser else "page", "url": f.get("_careers_final") or f["careers"]})
            out.append({"name": html.unescape(f["name"]), "origin": f["origin"], "careers": f["careers"], "sources": srcs})
    manual = json.loads((Path(__file__).parent / "manual_firms.json").read_text())
    byname = {norm(f["name"]): f for f in out}
    for m in manual:
        k = norm(m["name"])
        if k in byname and m.get("replace", True):
            byname[k]["sources"] = m["sources"]; byname[k]["manual"] = True
        elif k in byname:
            byname[k]["sources"] = dedupe(byname[k]["sources"] + m["sources"])
        else:
            byname[k] = {"name": m["name"], "origin": "manual", "careers": m.get("careers", ""), "sources": m["sources"], "manual": True}
    # known-bad feeds (shared/marketing hosts, dead boards) and non-employers
    BAD_SRC = re.compile(r"resources\.bamboohr|trends\.pinpointhq|jobs(americas|us|india-apac|europe)-gep\.icims|"
                         r"portagecareers|xycapital|linkedin\.com|mullerukireland|careers-analytics|"
                         r"sandboxpepsi|jobs\.rss$|invent\.ge/", re.I)
    DROP_FIRMS = {"trackr", "macrohive"}
    for f in byname.values():
        f["sources"] = [x for x in f["sources"] if not BAD_SRC.search(json.dumps(x))]
        for x in f["sources"]:      # strip tracking params from watched pages
            if "url" in x and x["type"] in ("page", "browser"):
                u = urlparse(x["url"])
                q = "&".join(kv for kv in u.query.split("&") if kv and not kv.startswith("utm_"))
                x["url"] = u._replace(query=q).geturl()
    for k in DROP_FIRMS:
        byname.pop(k, None)
    final = sorted(byname.values(), key=lambda f: f["name"].lower())
    OUT.write_text(json.dumps(final, indent=1, ensure_ascii=False))
    from collections import Counter
    c = Counter(s["type"] for f in final for s in f["sources"])
    print("written", len(final), "firms;", dict(c), "; no source:", sum(1 for f in final if not f["sources"]))


if __name__ == "__main__":
    main()
