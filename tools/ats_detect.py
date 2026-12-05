"""Detect job-board (ATS) feeds from arbitrary URLs / HTML. Used by build_firms.py."""
import re
from urllib.parse import urlparse

PATTERNS = [
    ("workday", re.compile(r"https?://([a-z0-9\-]+)\.(wd\d+)\.myworkdayjobs\.com/(?:[a-z]{2}-[A-Z]{2}/)?([A-Za-z0-9_\-]+)", re.I)),
    ("workday_site", re.compile(r"https?://(wd\d+)\.myworkdaysite\.com/(?:[a-z]{2}-[A-Z]{2}/)?recruiting/([a-z0-9_\-]+)/([A-Za-z0-9_\-]+)", re.I)),
    ("greenhouse", re.compile(r"(?:boards|job-boards)(?:\.eu)?\.greenhouse\.io/(?:embed/job_board(?:/js)?\?for=)?([A-Za-z0-9_\-]+)", re.I)),
    ("greenhouse", re.compile(r"boards-api\.greenhouse\.io/v1/boards/([A-Za-z0-9_\-]+)", re.I)),
    ("lever", re.compile(r"jobs\.(eu\.)?lever\.co/([A-Za-z0-9_\-\.]+)", re.I)),
    ("smartrecruiters", re.compile(r"(?:jobs|careers)\.smartrecruiters\.com/([A-Za-z0-9_\-]+)", re.I)),
    ("ashby", re.compile(r"jobs\.ashbyhq\.com/([A-Za-z0-9_\-\.%]+)", re.I)),
    ("workable", re.compile(r"apply\.workable\.com/([A-Za-z0-9_\-]+)", re.I)),
    ("workable", re.compile(r"https?://(?!www\.|apply\.|jobs\.)([a-z0-9\-]+)\.workable\.com", re.I)),
    ("pinpoint", re.compile(r"https?://([a-z0-9\-]+)\.pinpointhq\.com", re.I)),
    ("recruitee", re.compile(r"https?://([a-z0-9\-]+)\.recruitee\.com", re.I)),
    ("bamboohr", re.compile(r"https?://([a-z0-9\-]+)\.bamboohr\.com", re.I)),
    ("teamtailor", re.compile(r"(https?://(?!www\.|app\.|tt\.|career\.|assets)[a-z0-9\-\.]+\.teamtailor\.com)", re.I)),
    ("oracle", re.compile(r"https?://([a-z0-9\-]+\.fa(?:\.[a-z0-9\-]+)?\.oraclecloud\.com)/hcmUI/CandidateExperience/[a-z\-]+/sites/([A-Za-z0-9_]+)", re.I)),
    ("icims", re.compile(r"(https?://(?:careers|jobs|uk-careers|[a-z0-9\-]+)-?[a-z0-9\-]*\.icims\.com)", re.I)),
    ("eightfold", re.compile(r"https?://([a-z0-9\-]+\.eightfold\.ai)", re.I)),
    ("apptrkr", re.compile(r"https?://apptrkr\.io/([a-z0-9\-]+)", re.I)),
    ("taleo", re.compile(r"(https?://[a-z0-9\-]+\.taleo\.net/careersection/[^\"'\s]+)", re.I)),
    ("oleeo", re.compile(r"(https?://[a-z0-9\-]+\.tal\.net/vx/[^\"'\s<>]+)", re.I)),
    ("successfactors", re.compile(r"(https?://(?:career\d*|jobs)\.(?:sapsf|successfactors)\.(?:com|eu)/[^\"'\s<>]+)", re.I)),
    ("avature", re.compile(r"(https?://[a-z0-9\-]+\.avature\.net/[^\"'\s<>]*)", re.I)),
]
BAD_GH = {"embed", "v1", "jobs", "job_app", "js", "boards"}


def detect(url_or_html: str):
    """Yield source dicts found in a URL or HTML blob."""
    found = []
    for kind, rx in PATTERNS:
        for m in rx.finditer(url_or_html or ""):
            if kind == "workday":
                tenant, wd, site = m.group(1), m.group(2), m.group(3)
                if site.lower() in ("wday", "job", "jobs", "login", "en-us", "en-gb"):
                    continue
                found.append({"type": "workday", "url": f"https://{tenant}.{wd}.myworkdayjobs.com/{site}"})
            elif kind == "workday_site":
                wd, tenant, site = m.groups()
                found.append({"type": "workday", "url": f"https://{wd}.myworkdaysite.com/recruiting/{tenant}/{site}"})
            elif kind == "greenhouse":
                tok = m.group(1)
                if tok.lower() not in BAD_GH:
                    found.append({"type": "greenhouse", "token": tok})
            elif kind == "lever":
                s = {"type": "lever", "company": m.group(2)}
                if m.group(1):
                    s["eu"] = True
                found.append(s)
            elif kind == "smartrecruiters":
                if m.group(1).lower() not in ("api", "oneclick-ui"):
                    found.append({"type": "smartrecruiters", "company": m.group(1)})
            elif kind == "ashby":
                found.append({"type": "ashby", "org": m.group(1)})
            elif kind == "workable":
                if m.group(1).lower() not in ("api", "j", "careers", "help", "resources"):
                    found.append({"type": "workable", "account": m.group(1)})
            elif kind in ("pinpoint", "recruitee", "bamboohr"):
                if m.group(1).lower() not in ("www", "api", "app"):
                    found.append({"type": kind, "sub": m.group(1)})
            elif kind == "teamtailor":
                found.append({"type": "teamtailor", "url": m.group(1)})
            elif kind == "oracle":
                found.append({"type": "oracle", "host": m.group(1), "site": m.group(2)})
            elif kind == "icims":
                host = urlparse(m.group(1)).netloc
                if host.startswith(("www.", "cdn", "cookie")):
                    continue
                found.append({"type": "icims", "url": f"https://{host}"})
            elif kind == "eightfold":
                found.append({"type": "eightfold_host", "host": m.group(1)})
            elif kind == "apptrkr":
                found.append({"type": "browser", "url": f"https://apptrkr.io/{m.group(1)}", "via": "apptrkr"})
            elif kind == "oleeo":
                u = m.group(1)
                mm = re.match(r"(https?://[a-z0-9\-]+\.tal\.net/vx/)(.*?)candidate", u + "candidate", re.I)
                if not mm:
                    continue
                segs = [x for x in mm.group(2).split("/") if x and not re.match(r"(user|xf|wid|so|pm|pl)-?", x)]
                segs = [x for x in segs if not x.startswith(("lang-", "mobile-"))]
                appc = [x for x in segs if x.startswith("appcentre")]
                brand = [x for x in segs if x.startswith("brand-")]
                prefix = mm.group(1) + "lang-en-GB/mobile-0/" + ("appcentre-ext/" if appc else "") + (brand[0] + "/" if brand else "")
                vac = re.search(r"jobboard/vacancy/(\d+)", u)
                for v in ([vac.group(1)] if vac else ["1"]):
                    found.append({"type": "oleeo", "url": prefix + f"candidate/jobboard/vacancy/{v}/adv/"})
            else:   # taleo / successfactors / avature / successfactors / avature -> render the listing page
                found.append({"type": "browser", "url": m.group(1).split("?")[0] if kind != "oleeo" else m.group(1), "via": kind})
    # de-dup
    out, keys = [], set()
    for s in found:
        k = tuple(sorted((k, str(v).lower()) for k, v in s.items() if k != "via"))
        if k not in keys:
            keys.add(k)
            out.append(s)
    return out
