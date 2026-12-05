#!/usr/bin/env python3
"""Personal early-careers monitor.

Polls the job boards of every firm in firms.json, keeps the postings that look
like spring weeks / insight programmes / internships / off-cycle / industrial
placements in the UK, and pushes a phone notification (ntfy) the first time
each one appears.

Usage:
  python monitor.py              # normal run (alerts on new postings)
  python monitor.py --dry-run    # fetch + print, no notifications, no state write
  python monitor.py --only "Piper Sandler"   # run a subset (substring match)
  python monitor.py --test-push  # send a test notification and exit
"""
from __future__ import annotations

import argparse
import asyncio
import concurrent.futures as cf
import datetime as dt
import hashlib
import html
import json
import os
import re
import sys
import time
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urljoin, urlparse, quote

import requests

ROOT = Path(__file__).resolve().parent
FIRMS_FILE = ROOT / "firms.json"
STATE_DIR = ROOT / "state"
SEEN_FILE = STATE_DIR / "seen.json"
HEALTH_FILE = STATE_DIR / "health.json"
SNAPSHOT_FILE = STATE_DIR / "snapshot.json"
OPEN_NOW_FILE = ROOT / "OPEN_NOW.md"
STATUS_FILE = ROOT / "STATUS.md"
INVENTORY_FILE = ROOT / "INVENTORY.csv"
RUNS_FILE = STATE_DIR / "runs.json"

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Safari/537.36")
TIMEOUT = float(os.environ.get("HTTP_TIMEOUT", "25"))
NOW = dt.datetime.now(dt.timezone.utc)
T_START = time.time()

# --------------------------------------------------------------------------- #
# Settings (override with environment variables / GitHub secrets)
# --------------------------------------------------------------------------- #
NTFY_SERVER = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "")
NTFY_TOKEN = os.environ.get("NTFY_TOKEN", "")          # optional (private server)
INCLUDE_GRADUATE = os.environ.get("INCLUDE_GRADUATE", "0") == "1"
UK_ONLY = os.environ.get("UK_ONLY", "1") == "1"
MAX_PUSH_PER_RUN = int(os.environ.get("MAX_PUSH_PER_RUN", "40"))
RUN_EVERY_MIN = 15            # the workflow's schedule (*/15)
RUN_START = time.time()
# Hard time budget for one run (the Actions job is killed at 20 min and then saves nothing). The browser
# stage stops taking new sources after BROWSER_STOP_S; sources not reached are checked first next run.
RUN_BUDGET_S = int(os.environ.get("RUN_BUDGET_S", "720"))
BROWSER_STOP_S = RUN_BUDGET_S - 150
SLOW_BUCKETS = 3              # plain careers pages are split over 3 runs -> each checked every ~45 min
SLOW_EVERY_MIN = RUN_EVERY_MIN * SLOW_BUCKETS
SLOW_TYPES = {"page", "browser", "workable"}
CLOSE_AFTER_MISSES = 3        # consecutive successful checks without the posting before it's CLOSED
REOPEN_AFTER_HOURS = float(os.environ.get("REOPEN_AFTER_HOURS", "24"))
HEALTHCHECK_URL = os.environ.get("HEALTHCHECK_URL", "").rstrip("/")   # optional dead-man's-switch (healthchecks.io)
DEGRADED_SHARE = 0.25         # alert if more than this share of sources fail in one run
KEY_FIRM_DOWN_RUNS = 4        # alert when a key firm's feed fails this many runs in a row (~1 hour)
KEY_FIRMS = {"Goldman Sachs", "J.P. Morgan", "Morgan Stanley", "Barclays", "Citi", "Bank of America", "Deutsche Bank",
             "UBS", "HSBC", "BNP Paribas", "Nomura", "Jefferies", "Evercore", "Lazard", "Rothschild & Co",
             "Centerview Partners", "PJT Partners", "Moelis & Co", "Perella Weinberg Partners", "Houlihan Lokey",
             "Piper Sandler", "Blackstone", "BlackRock", "KKR", "Citadel", "Citadel Securities", "Jane Street",
             "Optiver", "Hudson River Trading", "IMC Trading", "Millennium Management", "Point72", "D.E. Shaw",
             "Man Group", "Fidelity International", "Schroders", "Lloyds Banking Group", "RBC Capital Markets",
             "MUFG", "Macquarie", "Standard Chartered", "Wells Fargo", "Squarepoint Capital", "Qube Research & Technologies"}       # a CLOSED posting that comes back after this long is alerted as re-opened   # workable rate-limits, so it goes in the 30-min tier

# --------------------------------------------------------------------------- #
# Classification
# --------------------------------------------------------------------------- #
# Spring weeks / insights. CORE = explicit programme wording; BRANDED = named programmes and diversity
# programmes ("Discover EY", "Explore HRT", "QT Connect", "Women in Trading"). BRANDED is only applied to
# job-board titles: on careers pages the same phrases are mostly marketing ("Discover Revolut", "Women in finance").
SPRING_CORE = (
    r"\bspring (week|weeks|insight|insights|intern|internship|internships|programme|program|placement|"
    r"analyst|associate|event|events|series|day|days|academy|experience|scheme|school|into|start)\b"
    r"|into spring\b|step into (summer|spring|banking|finance|\w+ 20\d\d)|insight (day|days|week|weeks|programme|"
    r"programmes|program|programs|event|events|evening|series|session|academy|experience)|early insights?\b|"
    r"\binsights? (programme|program)|discover(y)? (day|days|week|programme|program|event)|"
    r"\btaster (day|week|event|programme)|open (day|evening)|first[- ]year (insight|programme|program|internship|"
    r"intern|students?|undergrad|event|day|days|week|scheme|opportunit)|1st[- ]year (insight|programme|program|"
    r"internship|intern|students?|event|scheme)|fresher|winternship|launchpad|kickstarter|\bconnect 20\d\d|"
    r"\bprep (20\d\d|programme|program)|\btalent insights?\b")
SPRING_BRANDED = (
    r"future (leaders|talent|black leaders)|\bfutures\b.*\b(women|black|insight|programme|20\d\d)|"
    r"^(discover|explore|exploring|meet) (?-i:[A-Z])|(?-i:\b[A-Z][\w&]+) discover$|"
    r"\b(women|woman|female|females|black|bame|lgbt\w*|social mobility|diversity|diverse|neurodiver\w*|"
    r"first[- ]gen\w*)\b.{0,40}\b(in|into|who|leaders?|talent|mentorship|programme|program|insight|day|days|"
    r"week|series|academy|experience|futures?|development|20\d\d|finance|trading|banking|quant|consulting|"
    r"audit|investing|investment|markets)\b")

CATEGORIES = [
    # (key, label, emoji, regex) – first match wins
    ("spring", "Spring Week / Insight", "🌱", None),       # pattern = SPRING_CORE (+ SPRING_BRANDED for job boards)
    ("offcycle", "Off-Cycle Internship", "🔁",
     r"off[- ]?cycle|(winter|autumn|fall|spring|january|september|march|april) (intern|internship)"
     r"|\b(3|6|three|six)[- ]month (intern|internship|placement)|visiting (analyst|student)"),
    ("placement", "Industrial Placement", "🏭",
     r"industrial placement|industry placement|placement (year|student|students|programme|program|scheme|intern|analyst)|"
     r"year[- ]in[- ]industry|sandwich|\b1[23][- ]month (placement|intern|internship|programme|program)|"
     r"year[- ]long intern|work placement|(?<!private )(?<!re)\bplacements?\b|\bco-?op\b"),
    ("summer", "Summer Internship", "☀️",
     r"\bintern(s|ship|ships)?\b|summer (analyst|programme|program|scheme|placement|vacation|work|student|"
     r"undergrad\w*|associate|academy|investment analyst|financial analyst)|\bsummer\b.{0,30}\b(analyst|undergrad\w*)\b"
     r"|vacation scheme|work experience|undergraduate|penultimate|student programme|student program|"
     r"\bstudent (analyst|associate|placement|consultant|trader|researcher|assistant)|"
     r"working student|werkstudent|^stage\s*(h/f|[-–:]|de\b)|\bstage (h/f|de fin)|stagiaire|praktikum|praktikant|"
     r"accelerator (programme|program)|finance accelerator"),
    ("event", "Event / Programme", "📅",
     r"\b(event|events|conference|workshop|masterclass|bootcamp|boot camp|challenge|competition|academy|"
     r"invitational|open house|discovery series|event series|insight into)\b|hackathon"),
]
# Named early-insight programmes that don't say "spring"/"insight" in the title
KNOWN_PROGRAMMES_RE = re.compile(r"futurefocus|tomorrow'?s talent", re.I)
GRADUATE_RE = re.compile(r"graduate|grad scheme|\bgrad\b|new grad|analyst (programme|program)|"
                         r"full[- ]time (analyst|programme|program)|trainee", re.I)
# Explicit student words: these override the staff-role rule below
STUDENT_OVERRIDE_RE = re.compile(r"\bintern(s|ship|ships)?\b|\bstudents?\b|werkstudent|^stage\s*(h/f|[-–:]|de\b)|"
                                 r"spring (week|insight)|insight (programme|program|day|week)|off[- ]?cycle|"
                                 r"summer analyst|industrial placement|industry placement|placement year|year[- ]in[- ]industry|"
                                 r"\bplacement\b", re.I)
# Postgraduate-only roles. ("Summer Associate" is NOT here: UK consultancies/funds use it for undergraduate
# internships - Trackr lists L.E.K., BCG, Capital Group - and US MBA ones are removed by the UK filter.)
POSTGRAD_RE = re.compile(r"\b(mba|phd|ph\.d|doctoral|post-?doc)\b", re.I)
STAFF_RE = re.compile(r"\b(senior|vice president|vp|director|head of|managing director|executive director|"
                      r"principal|experienced|lateral|manager|executive|consultant|producer|coordinator|"
                      r"recruiter|officer|administrator|specialist|lead|supervisor|volunteer|helper|"
                      r"organiser|organizer|planner|agent|editor|designer|engineer [ivx]+\b|ftc|trainee|rep|representative|"
                      r"fixed[- ]term contract|private placement|replacement|internal|international)\b", re.I)
# "Placement" as a recruitment-industry job, not a student placement
PLACEMENT_STAFF_RE = re.compile(r"placement (consultant|executive|specialist|manager|officer|coordinator|advisor|"
                                r"lead|team|services)|\b(consultant|manager|executive|specialist)\b.*\bplacement\b|"
                                r"private placement|replacement", re.I)
EVENT_NEEDS_STUDENT = re.compile(r"student|undergrad|universit|women in|diversity|early careers?|"
                                 r"spring|intern|campus|first[- ]year|society|class of 20\d\d|\b20[2-3]\d\b|quant|"
                                 r"trading|series|open house|insight into", re.I)
CAT_RES = [(k, l, e, re.compile(r if r else SPRING_CORE + "|" + SPRING_BRANDED, re.I)) for k, l, e, r in CATEGORIES]
CAT_RES_STRICT = [(k, l, e, re.compile(r if r else SPRING_CORE, re.I)) for k, l, e, r in CATEGORIES]
# pre-university schemes (school pupils, school leavers) - not for undergraduates
PREUNI_RE = re.compile(r"school[- ]leavers?|aspiring school|sixth[- ]form|\byear 1[0-3]\b|a[- ]level|gcse|"
                       r"high school|secondary school|pre[- ]?uni", re.I)
EVENT_STRICT_RE = re.compile(r"student|undergrad|universit|campus|intern|spring|first[- ]year|class of 20\d\d|"
                             r"quant|trading|hackathon|challenge|competition|invitational|society|"
                             r"\b(lse|ucl|kcl|imperial|oxford|cambridge|warwick|lbs)\b", re.I)


def classify(title: str, strict: bool = False) -> str | None:
    """Return category key, or None if the title is not an early-careers programme.

    Rules (measured in tests/eval_classifier.py):
      1. postgraduate-only roles (MBA, PhD) are never alerts
      2. a staff-role word (manager, consultant, producer...) needs an explicit student word too,
         so 'Placement Consultant' is rejected but 'Intern Consultant' is kept
      3. otherwise the first matching category wins
    """
    t = " ".join(title.split())
    if not t:
        return None
    if POSTGRAD_RE.search(t) or re.search(r"\btest ?job\b", t, re.I) or PREUNI_RE.search(t):
        return None
    if re.search(r"graduate (program|programme|scheme|role|analyst|associate)", t, re.I) and not re.search(r"\bintern", t, re.I):
        return None
    # US banks' "Summer Associate Program" is the MBA intake (undergrads are "Summer Analysts")
    if re.search(r"summer associate", t, re.I) and re.search(r"investment banking|strats|summer associate program\b|"
                                                             r"americas|\|", t, re.I) and not re.search(r"\bintern", t, re.I):
        return None
    if KNOWN_PROGRAMMES_RE.search(t):
        return "spring"
    if PLACEMENT_STAFF_RE.search(t) and not re.search(r"\bintern|\bstudents?\b", t, re.I):
        return None
    if STAFF_RE.search(t) and not STUDENT_OVERRIDE_RE.search(t):
        return None
    for key, _l, _e, rx in (CAT_RES_STRICT if strict else CAT_RES):
        if rx.search(t):
            if key == "event" and strict and not EVENT_STRICT_RE.search(t):
                continue
            if key == "event" and re.search(r"\bacademy\b", t, re.I) and not EVENT_STRICT_RE.search(t) \
                    and not re.search(r"women|diversity|insight|summer|spring", t, re.I):
                continue
            if key == "event" and (not EVENT_NEEDS_STUDENT.search(t) or
                                   re.search(r"\b(associate|analyst|assistant|trainee|producer|manager|sales)\b", t, re.I)):
                continue
            if key == "spring" and re.search(r"spring(field|er|board)", t, re.I):
                continue
            return key
    if INCLUDE_GRADUATE and GRADUATE_RE.search(t):
        return "graduate"
    return None


CAT_META = {k: (l, e) for k, l, e, _ in CATEGORIES}


def rules_fingerprint():
    """Changes whenever the DETECTION RULES change (classifier, scraped-page, location rules)."""
    import inspect
    src = "".join(inspect.getsource(f) for f in (classify, looks_like_programme, uk_status, location_status,
                                                  title_location_status))
    src += json.dumps(CATEGORIES) + SPRING_CORE + SPRING_BRANDED + "".join(
        r.pattern for r in (STAFF_RE, POSTGRAD_RE, PLACEMENT_STAFF_RE, STUDENT_OVERRIDE_RE, EVENT_NEEDS_STUDENT,
                            KNOWN_PROGRAMMES_RE, NOT_TITLE_RE, STORY_RE, UMBRELLA_RE, FOREIGN_RE, FOREIGN_CITY_RE,
                            WEAK_UK_RE, STRONG_UK_RE, COUNTRY_CODE_RE, PREUNI_RE, EVENT_STRICT_RE))
    return hashlib.sha1(src.encode()).hexdigest()[:12]


def reader_fingerprint(source_type):
    """Changes whenever the code that READS this kind of source changes (it may start seeing more postings)."""
    import inspect
    fns = {"workday": [b_workday], "browser": [b_browser, extract_page_items], "page": [a_page, extract_page_items],
           "targetjobs": [b_targetjobs, finance_relevant]}.get(source_type) or [REQ_ADAPTERS.get(source_type)]
    return hashlib.sha1("".join(inspect.getsource(f) for f in fns if f).encode()).hexdigest()[:12]


def _h(x):
    return hashlib.sha1(str(x).encode()).hexdigest()[:8]


CAT_META["graduate"] = ("Graduate Programme", "🎓")

UK_TERMS = [
    "london", "united kingdom", "u.k", "england", "scotland", "wales", "northern ireland",
    "great britain", "britain", "edinburgh", "glasgow", "manchester", "birmingham", "leeds",
    "bristol", "belfast", "cardiff", "reading", "cambridge", "oxford", "newcastle", "liverpool",
    "sheffield", "nottingham", "southampton", "aberdeen", "chester", "bournemouth",
    "milton keynes", "leicester", "coventry", "brighton", "york", "guildford", "croydon",
    "canary wharf", "hertfordshire", "surrey", "kent", "northampton", "peterborough", "swindon",
    "ipswich", "norwich", "exeter", "plymouth", "poole", "harrogate", "halifax", "warrington",
    "solihull", "stockport", "crawley", "basingstoke", "watford", "luton", "chelmsford",
    "cheltenham", "gloucester", "dundee", "stirling", "swansea", "derby", "wolverhampton",
    "sunderland", "middlesbrough", "hull", "bradford", "wakefield", "preston", "bolton",
    "knutsford", "west malling", "horsham", "bath", "jersey", "guernsey", "isle of man",
    "farnborough", "woking", "slough", "maidenhead", "bracknell", "st albans", "hemel",
    "stevenage", "colchester", "worthing", "chichester", "winchester", "salisbury", "telford",
    "shrewsbury", "stoke", "lincoln", "doncaster", "barnsley", "huddersfield", "sale",
    "altrincham", "macclesfield", "wilmslow", "crewe", "lancaster", "carlisle", "durham",
    "darlington", "gateshead", "livingston", "falkirk", "paisley", "perth, uk", "inverness",
    "newport", "wrexham", "lisburn", "derry", "londonderry", "gbr", "remote - uk", "uk remote",
]
AMBIG_RE = re.compile(r"^\s*$|\b(multiple|various|\d+ locations|remote|emea|europe|global|"
                      r"anywhere|flexible|hybrid|tbc|n/a)\b", re.I)


STRONG_UK_RE = re.compile(r"\b(london|united kingdom|england|scotland|wales|northern ireland|"
                          r"great britain|uk|gb|gbr|u\.k\.?)\b", re.I)
WEAK_UK_RE = re.compile(r"\b(" + "|".join(re.escape(t) for t in UK_TERMS) + r")\b", re.I)
FOREIGN_RE = re.compile(r"(?i:\b(new york|new london|usa|u\.s\.a?|united states|america|canada|ontario|"
                        r"australia|massachusetts|pennsylvania|connecticut|north carolina|kentucky|"
                        r"ohio|india|ireland(?! northern)|dublin)\b)|,\s*(?:AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|"
                        r"HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|"
                        r"OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC|ON)\b")


FOREIGN_CITY_RE = re.compile(
    r"\b(new york|nyc|hong kong|paris|frankfurt|tokyo|singapore|madrid|milan|luxembourg|zurich|z\u00fcrich|"
    r"geneva|amsterdam|dubai|sydney|melbourne|mumbai|chicago|san francisco|boston|toronto|montreal|munich|"
    r"stockholm|dublin|warsaw|budapest|shanghai|beijing|seoul|riyadh|abu dhabi|doha|brussels|lisbon|"
    r"copenhagen|oslo|vienna|houston|dallas|los angeles|charlotte|miami|bangalore|bengaluru|hyderabad|"
    r"pune|chennai|delhi|gurgaon|tel aviv|sao paulo|s\u00e3o paulo|mexico|johannesburg|cape town|"
    r"menlo park|palo alto|greenwich|stamford|jersey city|philadelphia|atlanta|denver|minneapolis|"
    r"salt lake|seattle|austin|nashville|washington|baltimore|pittsburgh|columbus|bahrain|kuala lumpur|"
    r"manila|jakarta|bangkok|taipei|shenzhen|osaka|auckland|wellington|vancouver|calgary|krakow|"
    r"wroclaw|prague|bucharest|athens|rome|barcelona|lyon|hamburg|berlin|d\u00fcsseldorf|dusseldorf|"
    r"cologne|helsinki|tallinn|vilnius|riga|usa|americas|apac|"
    r"germany|france|italy|spain|switzerland|netherlands|japan|china|india|australia|canada|"
    r"brazil|united states|ireland|poland|sweden|uae|saudi|qatar)\b", re.I)


FOREIGN_LANG_RE = re.compile(r"\bh/f\b|\(m/w/d\)|\(w/m/d\)|\(m/f/d\)|\(all genders\)|^stage\b|stagiaire|alternance|"
                             r"werkstudent|praktikum|"
                             r"\b(new brunswick|nova scotia|quebec|québec|alberta|british columbia|manitoba)\b", re.I)


def title_location_status(title: str) -> str:
    """Infer location from a title like '2027 Summer Analyst – London' (Oleeo, careers pages).
    French/German job-title conventions ('Stage … H/F', 'Werkstudent (w/m/d)') imply a non-UK role."""
    t = title or ""
    if STRONG_UK_RE.search(t) or (WEAK_UK_RE.search(t) and not FOREIGN_RE.search(t)
                                  and not re.search(r"new york", t, re.I)):
        return "uk"
    if FOREIGN_CITY_RE.search(t) or US_STATE_RE.search(t) or re.search(r"\bNYC?\b|\bSF\b", t) or FOREIGN_LANG_RE.search(t):
        return "non-uk"
    return "unknown"


def location_status(loc: str, title: str) -> str:
    st = uk_status(loc) if (loc or "").strip() else "unknown"
    if st == "unknown":
        st = title_location_status(title)
    elif st == "non-uk" and title_location_status(title) == "uk":
        st = "uk"
    return st


COUNTRY_CODE_RE = re.compile(r",\s*(us|usa|ie|es|jp|au|fr|de|in|cn|sg|hk|ca|nl|ch|it|pl|br|mx|ae|kr|za|lu|be|"
                             r"se|dk|no|fi|at|pt|cz|hu|ro|ph|my|id|th|tw|il|sa|qa|tr|gr)\s*\)?\s*$|"
                             r"^(us|in|kor|ae|mex|can|aus|ind|deu|fra|esp|usa)\s*[-,]|\((fr|de|us|ie|es|it|nl|ch)\)|[-–]\s*us\s*$",
                             re.I)
US_STATE_RE = re.compile(r"\b(new jersey|maryland|pennsylvania|virginia|georgia|illinois|texas|california|florida|"
                         r"massachusetts|connecticut|north carolina|south carolina|ohio|michigan|minnesota|colorado|"
                         r"arizona|utah|washington|wisconsin|tennessee|missouri|indiana|kentucky|louisiana|oregon|"
                         r"wyoming|alabama|arkansas|delaware|iowa|kansas|nebraska|nevada|oklahoma|idaho|montana)\b", re.I)


US_CA_PREFIX_RE = re.compile(r"(?:^|[;,]\s*)(?:AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|"
                             r"NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC)\s+-\s|"
                             r"\bCA-(?:AB|BC|MB|NB|NL|NS|NT|NU|ON|PE|QC|SK|YT)\b|\bUS-[A-Z]{2}\b|^(?:USA|CAN),")


def _foreign(part: str) -> bool:
    return bool(US_CA_PREFIX_RE.search(part.strip()) or FOREIGN_RE.search(part) or COUNTRY_CODE_RE.search(part.strip()) or US_STATE_RE.search(part)
                or FOREIGN_CITY_RE.search(part))


def uk_status(loc: str) -> str:
    """'uk' | 'non-uk' | 'unknown'.  Multi-location strings count as UK if any part is UK.
    A part counts as UK on a strong marker (London, United Kingdom, gb...) or a UK town name that
    isn't accompanied by a foreign marker (so 'Cambridge, MA' and 'Newark, New Jersey' are foreign).
    Vague words (remote, hybrid, EMEA, '3 Locations') only make a posting 'unknown' when nothing
    foreign is named - unknown postings are kept and flagged 'check location'."""
    loc = loc or ""
    # places that contain a UK name but aren't in the UK
    loc_clean = re.sub(r"new london|london,?\s*(on|ontario|ky|kentucky|oh|ohio)\b|new england|new jersey|"
                       r"jersey city|new york|new hampshire|new hanover", " ", loc, flags=re.I)
    if loc_clean != loc and not re.search(r"\S", re.sub(r"[;,|/&\s-]|\b(and|or)\b", "", loc_clean)):
        return "non-uk"
    parts = [p.strip() for p in re.split(r"[;|/]|\bor\b|\band\b|&|,(?=\s*[A-Z][a-z]+(?:,|$))", loc_clean) if p.strip()]
    for p in parts:
        if re.search(r"new london|london,? (on|ontario|ky|kentucky|oh)\b|new england|new jersey|"
                     r"jersey city", p, re.I):
            continue
        if STRONG_UK_RE.search(p):
            return "uk"
        if WEAK_UK_RE.search(p) and not _foreign(p):
            return "uk"
    if _foreign(loc):
        return "non-uk"
    if AMBIG_RE.search(loc.lower()):
        return "unknown"
    return "non-uk"


# --------------------------------------------------------------------------- #
# HTTP helpers
# --------------------------------------------------------------------------- #
_session = requests.Session()
_session.headers.update({"User-Agent": UA, "Accept-Language": "en-GB,en;q=0.9"})


def get(url, **kw):
    kw.setdefault("timeout", TIMEOUT)
    r = _session.get(url, **kw)
    r.raise_for_status()
    return r


def post(url, **kw):
    kw.setdefault("timeout", TIMEOUT)
    r = _session.post(url, **kw)
    r.raise_for_status()
    return r


def strip_tags(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).strip()


def item(firm, src_key, native_id, title, location, url, posted=""):
    return {
        "id": f"{src_key}:{native_id}",
        "firm": firm,
        "title": " ".join((title or "").split()),
        "location": " ".join((location or "").split()),
        "url": url,
        "posted": posted or "",
    }


# --------------------------------------------------------------------------- #
# Adapters (requests-based). Each returns a list of raw items (unfiltered).
# --------------------------------------------------------------------------- #
TYPE_HINT_RE = re.compile(r"intern|placement|spring|insight|campus|student|off[- ]?cycle|work experience", re.I)


def a_greenhouse(firm, s):
    """Greenhouse. Many firms keep the programme type in custom metadata rather than the title
    (Optiver 'Website Level Mapping: Internship', IMC 'Worker Sub Type'); such values are appended to the
    title as a type hint (e.g. 'Quantitative Trader [Internship]') so the classifier can see them."""
    tok = s["token"]
    data = get(f"https://boards-api.greenhouse.io/v1/boards/{tok}/jobs?content=true").json()
    out = []
    for j in data.get("jobs", []):
        hints = sorted({str(x.get("value")) for x in j.get("metadata") or []
                        if x.get("value") and isinstance(x.get("value"), str) and TYPE_HINT_RE.search(x["value"])
                        and len(x["value"]) < 40})
        title = j.get("title") or ""
        if hints and not TYPE_HINT_RE.search(title):
            title = f"{title} [{', '.join(hints)}]"
        out.append(item(firm, f"gh:{tok}", j["id"], title, (j.get("location") or {}).get("name", ""),
                        j.get("absolute_url"), j.get("updated_at", "")))
    return out


def a_janestreet(firm, s):
    """Jane Street's own listing: the programme type is in 'availability' ('Summer Internship'), not the title."""
    d = get("https://www.janestreet.com/jobs/main.json").json()
    city = {"LDN": "London, United Kingdom", "NYC": "New York, NY", "HKG": "Hong Kong", "SGP": "Singapore",
            "CHI": "Chicago, IL", "ATX": "Austin, TX"}
    return [item(firm, "janestreet", j["id"], f"{j.get('position', '')} {j.get('availability', '')}".strip(),
                 city.get(j.get("city"), j.get("city", "")), f"https://www.janestreet.com/join-jane-street/position/{j['id']}/")
            for j in d]


def a_amazon(firm, s):
    """amazon.jobs public search API, UK student roles."""
    out = {}
    for q in s.get("queries", ["intern", "internship", "placement", "insight", "spring"]):
        for off in range(0, 300, 100):
            d = get("https://www.amazon.jobs/en/search.json", params={"base_query": q, "country": "GBR", "result_limit": 100,
                                                                     "offset": off, "sort": "recent"}).json()
            js = d.get("jobs") or []
            for j in js:
                out[j["id_icims"]] = item(firm, "amazon", j["id_icims"], j.get("title"), j.get("normalized_location") or
                                          j.get("location", ""), "https://www.amazon.jobs" + j.get("job_path", ""),
                                          j.get("posted_date", ""))
            if len(js) < 100:
                break
    return list(out.values())


def a_lever(firm, s):
    co = s["company"]
    host = "api.eu.lever.co" if s.get("eu") else "api.lever.co"
    data = get(f"https://{host}/v0/postings/{co}?mode=json").json()
    out = []
    for j in data:
        cats = j.get("categories") or {}
        loc = cats.get("location") or ", ".join(cats.get("allLocations") or [])
        out.append(item(firm, f"lever:{co}", j["id"], j.get("text"), loc, j.get("hostedUrl")))
    return out


def a_smartrecruiters(firm, s):
    co = s["company"]
    out, offset = [], 0
    while True:
        d = get(f"https://api.smartrecruiters.com/v1/companies/{co}/postings",
                params={"limit": 100, "offset": offset}).json()
        for j in d.get("content", []):
            loc = j.get("location") or {}
            locs = ", ".join(x for x in [loc.get("city"), loc.get("region"), loc.get("country")] if x)
            out.append(item(firm, f"sr:{co}", j["id"], j.get("name"), locs,
                            f"https://jobs.smartrecruiters.com/{co}/{j['id']}", j.get("releasedDate", "")))
        offset += 100
        if offset >= d.get("totalFound", 0) or offset > 2000:
            break
    return out


def a_ashby(firm, s):
    org = s["org"]
    d = get(f"https://api.ashbyhq.com/posting-api/job-board/{org}").json()
    out = []
    for j in d.get("jobs", []):
        locs = [j.get("location") or ""] + [x.get("location", "") for x in j.get("secondaryLocations") or []]
        out.append(item(firm, f"ashby:{org}", j.get("id"), j.get("title"), ", ".join(l for l in locs if l),
                        j.get("jobUrl"), j.get("publishedAt", "")))
    return out


import threading
_workable_lock = threading.Lock()


def a_workable(firm, s):
    """Workable rate-limits hard: one request at a time, spaced out, and no waiting/retrying on 429
    (the firm keeps its last snapshot and is tried again next cycle)."""
    acct = s["account"]
    with _workable_lock:
        time.sleep(5)
        r = _session.post(f"https://apply.workable.com/api/v3/accounts/{acct}/jobs", timeout=TIMEOUT,
                          json={"query": "", "location": [], "department": [], "worktype": [], "remote": []})
    r.raise_for_status()
    out = []
    for j in r.json().get("results", []):
        loc = j.get("location") or {}
        locs = ", ".join(x for x in [loc.get("city"), loc.get("region"), loc.get("country")] if x)
        out.append(item(firm, f"workable:{acct}", j.get("shortcode"), j.get("title"), locs,
                        f"https://apply.workable.com/{acct}/j/{j.get('shortcode')}/", j.get("published", "")))
    return out


def a_pinpoint(firm, s):
    sub = s["sub"]
    d = get(f"https://{sub}.pinpointhq.com/postings.json").json()
    out = []
    for j in d.get("data", []):
        loc = j.get("location") or {}
        locs = ", ".join(x for x in [loc.get("city"), loc.get("province"), loc.get("name")] if x) \
            if isinstance(loc, dict) else str(loc)
        out.append(item(firm, f"pinpoint:{sub}", j.get("id"), j.get("title"), locs, j.get("url")))
    return out


def a_recruitee(firm, s):
    sub = s["sub"]
    d = get(f"https://{sub}.recruitee.com/api/offers/").json()
    return [item(firm, f"recruitee:{sub}", j.get("id"), j.get("title"),
                 j.get("location") or j.get("city", ""), j.get("careers_url"), j.get("published_at", ""))
            for j in d.get("offers", [])]


def a_bamboohr(firm, s):
    sub = s["sub"]
    d = get(f"https://{sub}.bamboohr.com/careers/list", headers={"Accept": "application/json"}).json()
    out = []
    for j in d.get("result", []):
        loc = j.get("location") or {}
        locs = ", ".join(x for x in [loc.get("city"), loc.get("state")] if x) if isinstance(loc, dict) else ""
        if j.get("isRemote"):
            locs = (locs + " remote").strip()
        out.append(item(firm, f"bamboo:{sub}", j.get("id"), j.get("jobOpeningName"), locs,
                        f"https://{sub}.bamboohr.com/careers/{j.get('id')}"))
    return out


def a_teamtailor(firm, s):
    base = s["url"].rstrip("/")
    r = get(base + "/jobs.rss")
    root = ET.fromstring(r.content)
    out = []
    for it in root.iter("item"):
        title = it.findtext("title") or ""
        link = it.findtext("link") or ""
        loc = " ".join((e.text or "") for e in it if e.tag.endswith("location") or e.tag.endswith("city"))
        out.append(item(firm, f"tt:{urlparse(base).netloc}", link.rsplit("/", 1)[-1], title, loc, link))
    return out


def a_oracle(firm, s):
    """Oracle Recruiting Cloud. Keyword search is fuzzy, so: the newest ORACLE_NEWEST postings with no keyword
    (newest-first, so new postings are always inside the window) plus up to ORACLE_PER_KEYWORD per keyword,
    paging 100 at a time. Flags a TRUNCATED scan if a window is exhausted before the end of results."""
    host, site = s["host"], s["site"]
    out, seen_ids, truncated = [], set(), []
    # Preferred: the site's own UK location facet -> the COMPLETE UK listing (no keyword windows needed)
    uk_facet = None
    try:
        fd = get(f"https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true&expand=locationsFacet"
                 f"&finder=findReqs;siteNumber={site},facetsList=LOCATIONS,limit=1", headers={"Accept": "application/json"}).json()
        for l in (fd.get("items") or [{}])[0].get("locationsFacet") or []:
            if (l.get("Name") or "").strip().lower() in ("united kingdom", "uk", "great britain"):
                uk_facet = l.get("Id")
    except Exception:
        pass
    if uk_facet:
        plan = [("@uk", ORACLE_UK_MAX)]
    else:
        plan = [("", ORACLE_NEWEST)] + [(kw, ORACLE_PER_KEYWORD) for kw in
                                        s.get("keywords", ["intern", "spring", "insight", "placement", "off-cycle", "summer"])]
    for kw, cap in plan:
        off = 0
        while off < cap:
            kwpart = f"selectedLocationsFacet={uk_facet}," if kw == "@uk" else f"keyword={quote(kw)}," if kw else ""
            url = (f"https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true"
                   f"&expand=requisitionList.secondaryLocations&finder=findReqs;siteNumber={site},"
                   f"{kwpart}limit=100,offset={off},sortBy=POSTING_DATES_DESC")
            d = get(url, headers={"Accept": "application/json"}).json()
            blk = (d.get("items") or [{}])[0]
            reqs = blk.get("requisitionList", []) or []
            for j in reqs:
                if j["Id"] in seen_ids:
                    continue
                seen_ids.add(j["Id"])
                locs = [j.get("PrimaryLocation") or ""] + [x.get("Name", "") for x in j.get("secondaryLocations") or []]
                out.append(item(firm, f"oracle:{host}:{site}", j["Id"], j.get("Title"), "; ".join(locs),
                                f"https://{host}/hcmUI/CandidateExperience/en/sites/{site}/job/{j['Id']}",
                                j.get("PostedDate", "")))
            total = blk.get("TotalJobsCount") or 0
            off += 100
            if len(reqs) < 100 or off >= total:
                break
        else:
            if kw:                                     # window exhausted before the end of results
                truncated.append("UK listing" if kw == "@uk" else kw)
    if truncated:
        s["_partial"] = f"TRUNCATED search (Oracle keyword window full: {', '.join(truncated)})"
    return out


def a_icims(firm, s):
    base = s["url"].rstrip("/")
    out = []
    for kw in ["intern", "spring", "placement", "insight"]:
        r = get(f"{base}/jobs/search?ss=1&searchKeyword={quote(kw)}&in_iframe=1")
        for m in re.finditer(r'href="([^"]+/jobs/(\d+)/[^"]+)"[^>]*>\s*(?:<[^>]+>\s*)*([^<]{3,200})', r.text):
            href, jid, title = m.group(1), m.group(2), strip_tags(m.group(3))
            out.append(item(firm, f"icims:{urlparse(base).netloc}", jid, title, "", href.split("?")[0]))
    return out


def a_eightfold(firm, s):
    host, domain = s["host"], s["domain"]
    out = []
    for kw in ["intern", "spring", "insight", "placement"]:
        d = get(f"https://{host}/api/apply/v2/jobs", params={"domain": domain, "query": kw, "num": 100}).json()
        for j in d.get("positions", []):
            locs = "; ".join(j.get("locations") or [j.get("location", "")])
            out.append(item(firm, f"eightfold:{host}", j.get("id"), j.get("name"), locs,
                            j.get("canonicalPositionUrl") or f"https://{host}/careers/job/{j.get('id')}"))
    return out


def _oleeo_parse(firm, text, base_url, out):
    host = urlparse(base_url).netloc
    for row in re.findall(r"<tr\b.*?</tr>", text, re.S | re.I) or [text]:
        for href, oid, title in re.findall(r'href="([^"]*/opp/(\d+)-[^"]+)"[^>]*>(.*?)</a>', row, re.S):
            title = strip_tags(title)
            rest = strip_tags(row).replace(title, " ") if row is not text else ""
            rest = re.sub(rf"\b{oid}\b", " ", rest)
            out[oid] = item(firm, f"oleeo:{host}", oid, title, " ".join(rest.split())[:120],
                            urljoin(base_url, html.unescape(href)).split("?")[0])


def a_oleeo(firm, s):
    """Oleeo / tal.net (Morgan Stanley, BofA, Nomura, Jefferies, Moelis, BlackRock, Evercore, ...).
    Follows every job board ('vacancy/N') and every brand linked from the first page."""
    r = get(s["url"])
    out = {}
    _oleeo_parse(firm, r.text, r.url, out)
    host = urlparse(r.url).netloc
    boards = set(re.findall(r'href="(https://[^"]+/candidate/jobboard/vacancy/\d+/adv/?)"', r.text))
    if not s.get("no_brand_scan"):
        for brand in sorted(set(re.findall(r"/(brand-\d+)/", r.text)))[:4]:
            for v in (1, 2):
                boards.add(f"https://{host}/vx/lang-en-GB/mobile-0/appcentre-ext/{brand}/candidate/jobboard/vacancy/{v}/adv/")
    boards.discard(r.url)
    fetched = set()
    for b in sorted(boards)[:10]:
        try:
            rb = get(b)
            if rb.url in fetched:
                continue
            fetched.add(rb.url)
            _oleeo_parse(firm, rb.text, rb.url, out)
        except Exception:
            pass
    return list(out.values())


LINK_RE = re.compile(r"<a\b[^>]*href=[\"']([^\"'#]+)[\"'][^>]*>(.*?)</a>", re.I | re.S)
HEAD_RE = re.compile(r"<(h[1-4]|li|td|button)\b[^>]*>([^<]{6,160})</\1>", re.I)
RELDATE_RE = re.compile(r"\b(posted|updated)?\s*(today|yesterday|\d+\+?\s*(minute|hour|day|week|month)s?\s*ago)\b", re.I)


NOT_TITLE_RE = re.compile(
    r"^(are|is|do|does|can|how|why|what|when|who|where|learn|read|find out|explore|meet|hear|see|"
    r"article|discover more|discover how|discover what|discover unique|watch|view all|"
    r"check|click|download|sign up|subscribe|our |we |you |your )|\?|class of|"
    r"\b(19|20)(0\d|1\d|2[0-5])\b|cookie|privacy|blog|news|story|stories|testimonial|faq", re.I)


GENERIC_WORDS = set("""internship internships intern interns placement placements programme programmes program
    programs insight insights opportunities opportunity summer industrial graduate graduates and & our the
    early careers career student students undergraduate undergraduates work experience areas year in
    industry 12-month 12 month high impact hands-on entry-level roles jobs for of a an with to at
    spring week weeks events event day days scheme schemes find apply explore your you view all see more - – | , : / ( )""".split())
UMBRELLA_RE = re.compile(r"\b(internships|placements|graduates?|jobs|roles|programmes|programs|opportunities|"
                         r"apprenticeships|schemes)\b", re.I)
STORY_RE = re.compile(r"\b(my|journey|working as|working at|life as|day in the life|meet|story|stories|hear from|perks|"
                      r"benefits|faqs?|tips|article|application process|how to|learn more|find out|annual report|"
                      r"solutions|celebration|championing)\b|\bfrom\b.+\bto\b|"
                      r"\binterns$", re.I)


def looks_like_programme(text):
    """Extra guard for scraped careers pages, which mix real programme links with headings, nav and blog
    posts. A scraped line must name a *specific* programme: it needs a year, an apply call-to-action or
    at least two qualifying words beyond generic vocabulary ('Sheffield Tech Insight Programme')."""
    if "@" in text or "http" in text.lower() or re.search(r"\b(sale|discount|membership)\b|£|\$", text, re.I):
        return False
    if len(text) < 5 or len(text) > 110 or text.endswith((".", "!", ":")):
        return False
    if NOT_TITLE_RE.search(text) or STORY_RE.search(text):
        return False
    letters = re.sub(r"[^A-Za-z]", "", text)
    if len(letters) > 8 and letters.isupper():
        return False                        # SHOUTY NAV HEADINGS ("DISCOVER US")
    if not classify(text, strict=True):
        return False
    if len(set(m.lower() for m in UMBRELLA_RE.findall(text))) >= 2:
        return False                        # "Graduate Jobs, Internships & Placements" – a menu, not a programme
    has_year = bool(re.search(r"\b20[2-3]\d\b", text))
    has_apply = bool(re.search(r"\bapply\b", text, re.I))
    words = [w for w in re.findall(r"[\w'&-]+", text.lower()) if w not in GENERIC_WORDS and not w.isdigit()]
    plural_generic = bool(re.search(r"\b(internships|placements|programmes|programs|insights)\s*$", text, re.I))
    if has_year or has_apply:
        return True
    singular = bool(re.search(r"\b(intern|internship|placement|insight (day|week|programme|program))\b", text, re.I))
    return len(words) >= (1 if singular else 2) and not plural_generic


def extract_page_items(firm, key, page_url, html_text, anchors=None):
    """Generic: any link or short text block on the page that looks like a programme."""
    out = {}
    if anchors is None:
        anchors = []
        for h, t in LINK_RE.findall(html_text):
            try:
                anchors.append((urljoin(page_url, html.unescape(h)), strip_tags(t)))
            except ValueError:
                pass
    for href, text in anchors:
        text = (text or "").strip()
        if len(text) > 110:                      # job "cards": "Title: long description..." -> keep the title
            first = text.split("\n")[0]
            text = first.split(": ")[0] if ": " in first else first
        text = re.sub(r"^icon(?=[A-Z])", "", text)
        text = RELDATE_RE.sub("", " ".join(text.split())).strip()
        if not looks_like_programme(text):
            continue
        nid = hashlib.sha1(text.lower().encode()).hexdigest()[:12]
        out[nid] = item(firm, key, nid, text, "", href)
    for _tag, text in HEAD_RE.findall(html_text or ""):
        text = RELDATE_RE.sub("", " ".join(strip_tags(text).split())).strip()
        if not looks_like_programme(text):
            continue
        nid = hashlib.sha1(text.lower().encode()).hexdigest()[:12]
        out.setdefault(nid, item(firm, key, nid, text, "", page_url))
    return list(out.values())


RETRYABLE = (429, 500, 502, 503, 504)
ORACLE_NEWEST = int(os.environ.get("ORACLE_NEWEST", "600"))
ORACLE_PER_KEYWORD = int(os.environ.get("ORACLE_PER_KEYWORD", "300"))
ORACLE_UK_MAX = int(os.environ.get("ORACLE_UK_MAX", "2000"))


def fetch_with_backoff(firm, s, attempts=3, base=float(os.environ.get("RETRY_BASE_SECONDS", "2"))):
    """Run a source adapter with exponential backoff + jitter on transient failures (connection errors,
    timeouts, 429, 5xx). Honours a short Retry-After. Workable is not retried (it rate-limits hard;
    the source keeps its last snapshot and is tried next cycle)."""
    import random
    for n in range(attempts):
        try:
            return REQ_ADAPTERS[s["type"]](firm, s)
        except requests.HTTPError as e:
            code = e.response.status_code if e.response is not None else 0
            if code not in RETRYABLE or s["type"] == "workable" or n == attempts - 1:
                raise
            ra = e.response.headers.get("Retry-After", "") if e.response is not None else ""
            wait = float(ra) if ra.isdigit() and int(ra) <= 30 else base * 2 ** n
        except (requests.ConnectionError, requests.Timeout):
            if n == attempts - 1:
                raise
            wait = base * 2 ** n
        time.sleep(wait + random.uniform(0, wait / 2))


def a_file(firm, s):
    """Local JSON feed - used by the test-suite to simulate an employer board."""
    p = s["path"]
    data = get(p).json() if p.startswith("http") else json.loads(Path(p).read_text())
    if isinstance(data, dict):
        if data.get("partial"):
            s["_partial"] = "PARTIAL scan (simulated)"
        data = data["items"]
    return [item(firm, f"file:{s['path']}", j["id"], j["title"], j.get("location", ""), j["url"]) for j in data]


def a_page(firm, s):
    url = s["url"]
    r = _session.get(url, timeout=TIMEOUT)
    if r.status_code in (401, 403) or "just a moment" in r.text[:3000].lower():
        raise BlockedError(f"HTTP {r.status_code} / bot protection")
    r.raise_for_status()
    return extract_page_items(firm, f"page:{url}", url, r.text)


REQ_ADAPTERS = {
    "greenhouse": a_greenhouse, "lever": a_lever, "smartrecruiters": a_smartrecruiters,
    "ashby": a_ashby, "workable": a_workable, "pinpoint": a_pinpoint, "recruitee": a_recruitee,
    "bamboohr": a_bamboohr, "teamtailor": a_teamtailor, "oracle": a_oracle, "icims": a_icims,
    "eightfold": a_eightfold, "page": a_page, "oleeo": a_oleeo, "file": a_file,
    "janestreet": a_janestreet, "amazon": a_amazon,
}
BROWSER_TYPES = {"workday", "browser", "targetjobs"}


def source_key(s):
    t = s["type"]
    v = s.get("url") or s.get("path") or s.get("token") or s.get("company") or s.get("org") or s.get("account") \
        or s.get("sub") or f"{s.get('host')}/{s.get('site', '')}"
    return f"{t}:{v}"


# --------------------------------------------------------------------------- #
# Browser adapters (Workday sits behind Cloudflare; SPAs need rendering)
# --------------------------------------------------------------------------- #
# 7 searches (was 12). Workday's search is fuzzy ("intern" also returns most internships), and on a random
# sample of 20 boards these 7 found all 52 matching UK postings the 12 found, with 36% fewer requests.
WD_QUERIES = ["intern", "internship", "spring", "placement", "insight", "student", "off cycle"]
WD_MAX_PAGES = 10     # per search term (20 results/page). Paging continues while a page still contains
                      # matching programmes; if the cap is hit while matches continue, the source is
                      # reported as TRUNCATED in STATUS.md instead of silently missing postings.


def parse_workday(url):
    u = urlparse(url)
    host = u.netloc
    parts = [p for p in u.path.split("/") if p]
    if "myworkdaysite.com" in host:          # wd1.myworkdaysite.com/recruiting/{tenant}/{site}
        i = parts.index("recruiting") if "recruiting" in parts else 0
        tenant, site = parts[i + 1], parts[i + 2]
        return host, tenant, site, f"https://{host}/recruiting/{tenant}/{site}"
    tenant = host.split(".")[0]
    parts = [p for p in parts if not re.fullmatch(r"[a-z]{2}-[A-Z]{2}", p)]
    site = parts[0]
    return host, tenant, site, f"https://{host}/{site}"


WD_STATE = {"limited_streak": 0}    # consecutive Workday boards that hit HTTP 429 this run
WD_BREAKER_STREAK = 4               # after this many in a row, stop Workday for the rest of the run


async def b_workday(page, firm, s):
    host, tenant, site, home = parse_workday(s["url"])
    await page.goto(home, wait_until="domcontentloaded", timeout=45000)
    try:
        await page.wait_for_load_state("networkidle", timeout=8000)
    except Exception:
        pass
    api = f"/wday/cxs/{tenant}/{site}/jobs"
    queries = s.get("queries", WD_QUERIES)
    # Workday rate-limits GitHub's shared IP ranges per run (first GitHub run: 142 of 183 boards got HTTP 429;
    # with retries it got worse, because retries spend the same allowance). So: at most 3 searches at a time,
    # NO retry on 429 (stop the board at the first 429), one retry on 5xx, and a run-wide circuit breaker in
    # the browser stage that stops Workday once boards keep hitting 429 - unchecked boards go first next run.
    js = """async ([api, reqs]) => {
      const one = async ([q, off]) => {
        for (let attempt = 0; attempt < 2; attempt++) {
          if (attempt) await new Promise(r => setTimeout(r, 1500 + Math.random() * 500));
          try {
            const r = await fetch(api, {method:'POST', headers:{'Content-Type':'application/json','Accept':'application/json'},
                body: JSON.stringify({appliedFacets:{}, limit:20, offset:off, searchText:q})});
            if (r.ok) { const d = await r.json(); d.q = q; d.off = off; return d; }
            if (r.status < 500 || attempt === 1) return {error: r.status, q, off};
          } catch (e) { if (attempt === 1) return {error: String(e).slice(0, 60), q, off}; }
        }
      };
      const out = [];
      for (let i = 0; i < reqs.length; i += 3) {
        const got = await Promise.all(reqs.slice(i, i + 3).map(one));
        out.push(...got);
        if (got.some(d => d.error === 429)) {          // rate-limited: don't spend more of the allowance
          for (const [q, off] of reqs.slice(i + 3)) out.push({error: 'not sent (429)', q, off});
          break;
        }
        await new Promise(r => setTimeout(r, 200));
      }
      return out; }"""

    async def run(reqs):
        try:
            return await page.evaluate(js, [api, reqs])
        except Exception as e:      # page navigated (locale redirect) - wait and retry once
            if "context was destroyed" not in str(e) and "navigation" not in str(e):
                raise
            await page.wait_for_load_state("domcontentloaded")
            await page.wait_for_timeout(1500)
            return await page.evaluate(js, [api, reqs])

    out, errors, truncated, err_codes = {}, 0, [], {}
    totals = {}                     # Workday only reports 'total' on the first page of a search
    batch = [[q, 0] for q in queries]
    for page_no in range(WD_MAX_PAGES):
        if not batch:
            break
        nxt = []
        for d in await run(batch):
            if "error" in d:
                errors += 1
                err_codes[str(d["error"])] = err_codes.get(str(d["error"]), 0) + 1
                continue
            posts = d.get("jobPostings") or []
            if d["off"] == 0:
                totals[d["q"]] = d.get("total") or 0
            new_ids = 0
            for j in posts:
                path = j.get("externalPath", "")
                if not path:
                    continue
                jid = path.rsplit("/", 1)[-1] or (j.get("bulletFields") or [path])[0]
                new_ids += jid not in out
                out[jid] = item(firm, f"wd:{tenant}/{site}", jid, j.get("title"), j.get("locationsText", ""),
                                f"https://{host}/en-US/{site}{path}", j.get("postedOn", ""))
                out[jid]["_wdpath"] = path
            # stop at the end of results, or when a page repeats what we already have (some boards loop)
            more = d["off"] + 20 < totals.get(d["q"], 0) and posts and new_ids > 0
            page_has_matches = any(classify(j.get("title") or "") for j in posts)
            # first two pages always; after that only keep going while results are still relevant
            if more and (page_no < 1 or page_has_matches):
                if page_no == WD_MAX_PAGES - 1:
                    truncated.append(d["q"])
                else:
                    nxt.append([d["q"], d["off"] + 20])
        batch = nxt
    if truncated:
        s["_partial"] = f"TRUNCATED search (page cap hit while still matching: {', '.join(truncated)})"
    codes = ", ".join(f"{k}×{v}" for k, v in sorted(err_codes.items()))
    if not truncated and errors:
        s["_partial"] = f"PARTIAL scan ({errors} of {len(queries)} searches failed: {codes})"
    if "429" in err_codes:
        WD_STATE["limited_streak"] += 1
    elif not errors:
        WD_STATE["limited_streak"] = 0
    if errors and not out:
        raise RuntimeError(f"workday api errors ({errors}: {codes})")
    if errors > len(queries) // 2:
        raise RuntimeError(f"workday partial failure ({errors} errors: {codes}; {len(out)} items)")
    return list(out.values())


async def b_workday_detail(page, s, it):
    """Workday job API: full location list, country and description (for the eligibility decision)."""
    host, tenant, site, _ = parse_workday(s["url"])
    d = await page.evaluate("""async (u) => { const r = await fetch(u, {headers:{'Accept':'application/json'}});
                                 return r.ok ? await r.json() : {}; }""",
                            f"/wday/cxs/{tenant}/{site}{it['_wdpath']}")
    info = d.get("jobPostingInfo") or {}
    locs = [info.get("location", "")] + list(info.get("additionalLocations") or [])
    country = (info.get("country") or {}).get("descriptor", "") if isinstance(info.get("country"), dict) else ""
    return {"via": "workday job API", "location": "; ".join(l for l in locs if l), "country": country,
            "text": strip_tags(info.get("jobDescription", ""))[:20000], "individual": bool(info)}


FINANCE_RE = re.compile(r"financ|bank|invest|trading|trader|markets?\b|audit|tax\b|actuar|insur|risk|accounting|accountan|"
                        r"wealth|asset|capital|treasury|econom|\bquant\b|quantitative|m&a|merger|equit|credit|fund|private equity|"
                        r"broking|broker|compliance|portfolio|valuation|deals?\b|transaction|lending|payments", re.I)


NONFIN_RE = re.compile(r"medical|clinical|pharma|surveying|construction|nursing|laborator|chemi|mechanical|civil eng|"
                       r"electrical|manufactur|engineering(?!.*financ)|scientif|healthcare|hospitality|retail store|fashion", re.I)
STRONG_FIN_RE = re.compile(r"financ|bank|invest|trading|trader|audit|tax\b|actuar|wealth|asset manage|capital markets|"
                           r"treasury|m&a|private equity|fund|accounting|accountan|economi", re.I)
UNIVERSE_NAMES: set = set()        # normalised names of the monitored finance firms (filled in main)


def finance_relevant(title, employer):
    """For aggregator search pages that aren't sector-filtered."""
    if re.sub(r"[^a-z0-9]", "", (employer or "").lower().replace("&", "and")) in UNIVERSE_NAMES:
        return True
    t = f"{title} {employer}"
    if NONFIN_RE.search(t) and not STRONG_FIN_RE.search(t):
        return False
    return bool(FINANCE_RE.search(t))


async def b_targetjobs(page, firm, s):
    """targetjobs.co.uk listing/search page (robots.txt allows crawling). Results are ordered promoted-first then
    randomly, so every check loads the COMPLETE list ('Load More' until it disappears) before diffing.
    Options: city (keep postings whose location mentions it), finance_only (keep finance-relevant postings,
    for keyword-search pages that aren't sector-filtered)."""
    url = s["url"]
    await page.goto(url, wait_until="networkidle", timeout=60000)
    for _ in range(25):
        btn = await page.query_selector('button:has-text("Load More")')
        if not btn:
            break
        await btn.click()
        await page.wait_for_timeout(1500)
    else:
        s["_partial"] = "TRUNCATED (targetjobs Load More limit)"
    cards = await page.eval_on_selector_all('a[data-cy="card:view-opportunity"], a[href^="/jobs/"]', """els => els.map(a =>
        [a.getAttribute('href'), a.getAttribute('aria-label') || '', a.innerText])""")
    out = {}
    for href, label, text in cards:
        if not href or not href.startswith("/jobs/") or href in out:
            continue
        lab = re.sub(r"^Link to\s+", "", label or "")
        title, _, employer = lab.rpartition(" - ") if " - " in lab else (lab, "", "")
        lines = [l.strip() for l in (text or "").split("\n") if l.strip() and l.strip() not in ("SPOTLIGHT", "FEATURED", "Add to 'My Jobs'")]
        loc = ""
        if title and title in lines:
            i = lines.index(title)
            loc = lines[i + 1] if i + 1 < len(lines) and not re.search(r"days? to apply|£|\$", lines[i + 1]) else ""
        if s.get("city") and s["city"].lower() not in loc.lower():
            continue
        if s.get("finance_only") and not finance_relevant(title, employer):
            continue
        jid = href.rstrip("/").rsplit("-", 1)[-1]
        it = item(employer or firm, f"targetjobs:{url}", jid, title, loc, "https://targetjobs.co.uk" + href)
        it["via_aggregator"] = "targetjobs"
        out[href] = it
    if not cards:
        raise RuntimeError("no job cards rendered")
    return list(out.values())


class BlockedError(Exception):
    """The site served a bot-protection challenge / 403. We don't try to get around these."""


async def b_browser(page, firm, s):
    url = s["url"]
    resp = await page.goto(url, wait_until="domcontentloaded", timeout=45000)
    title = (await page.title() or "").lower()
    if (resp and resp.status in (401, 403, 429)) or "just a moment" in title or "attention required" in title:
        raise BlockedError(f"HTTP {resp.status if resp else '?'} / bot protection ('{title[:40]}')")
    try:
        await page.wait_for_load_state("networkidle", timeout=12000)
    except Exception:
        pass
    anchors = await page.evaluate(
        "() => [...document.querySelectorAll('a')].map(a => [a.href, (a.innerText||'').trim()])")
    body = await page.content()
    return extract_page_items(firm, f"browser:{url}", url, body, anchors=[tuple(a) for a in anchors])


BROWSER_NOT_REACHED: list = []


async def run_browser_sources(jobs, results, health_cb, concurrency=4):
    if not jobs:
        return
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        exe = os.environ.get("CHROMIUM_PATH") or None
        browser = await pw.chromium.launch(args=["--no-sandbox"], executable_path=exe)
        ctx = await browser.new_context(user_agent=UA, locale="en-GB")
        await ctx.route("**/*", lambda r: r.abort() if r.request.resource_type in
                        ("image", "font", "media", "stylesheet") else r.continue_())
        q: asyncio.Queue = asyncio.Queue()
        for j in jobs:
            q.put_nowait(j)

        done = [0]
        not_reached = []

        async def worker():
            page = await ctx.new_page()
            while not q.empty():
                firm, s = q.get_nowait()
                if time.time() - RUN_START > BROWSER_STOP_S or \
                        (s["type"] == "workday" and WD_STATE["limited_streak"] >= WD_BREAKER_STREAK):
                    not_reached.append(source_key(s))
                    continue
                done[0] += 1
                if done[0] % 50 == 0:
                    print(f"  browser: {done[0]}/{len(jobs)} sources started, {time.time() - RUN_START:.0f}s into run")
                key = source_key(s)
                t0 = time.time()
                fn = b_workday if s["type"] == "workday" else b_targetjobs if s["type"] == "targetjobs" else b_browser
                try:
                    try:
                        items = await asyncio.wait_for(fn(page, firm, s), timeout=150)
                    except Exception as e1:      # one retry on a fresh page (transient network/render errors)
                        if "workday api errors" in str(e1) or "partial failure" in str(e1) or \
                                time.time() - RUN_START > BROWSER_STOP_S:
                            raise                    # rate-limited: retrying straight away only makes it worse
                        try:
                            await page.close()
                        except Exception:
                            pass
                        page = await ctx.new_page()
                        await asyncio.sleep(2)
                        items = await asyncio.wait_for(fn(page, firm, s), timeout=150)
                    results.append((firm, s, items, page))
                    note = f"{len(items)} items"
                    if s.get("_partial"):
                        note = s["_partial"] + " - " + note
                    health_cb(key, firm, True, note, time.time() - t0)
                except Exception as e:
                    health_cb(key, firm, False, f"{type(e).__name__}: {str(e)[:160]}", time.time() - t0)
                    try:
                        await page.close()
                    except Exception:
                        pass
                    page = await ctx.new_page()
            # keep page open for location look-ups; closed with browser

        await asyncio.gather(*[worker() for _ in range(concurrency)])
        if WD_STATE["limited_streak"] >= WD_BREAKER_STREAK:
            print(f"  Workday rate limit (HTTP 429 on {WD_BREAKER_STREAK} boards in a row): stopped Workday for this run")
        if not_reached:
            print(f"  {len(not_reached)} browser sources not reached this run (time budget / rate limit); "
                  f"they go first next run")
        global BROWSER_NOT_REACHED
        BROWSER_NOT_REACHED = not_reached
        # Resolve ambiguous Workday locations for brand-new candidates only
        global _pending_wd_resolve
        loc_page = await ctx.new_page()
        # Closure checks for Workday postings (Cloudflare blocks plain requests, so use the job API here)
        # oldest pending checks first, so a backlog can't starve particular postings
        for iid, rec in sorted(_wd_closure_checks.items(), key=lambda kv: kv[1].get("last_verified", ""))[:80]:
            if time.time() - RUN_START > RUN_BUDGET_S - 90 or WD_STATE["limited_streak"] >= WD_BREAKER_STREAK:
                break                                # left pending; picked up next run
            try:
                m_ = re.match(r"workday:(https://[^/]+)/(?:recruiting/[^/]+/)?([^/]+)", rec["src"])
                host, tenant, site, home = parse_workday(rec["src"].split(":", 1)[1])
                path = "/job/" + rec["url"].split("/job/", 1)[1] if "/job/" in rec["url"] else ""
                if not path:
                    _wd_closure_results[iid] = ("inconclusive", "no Workday job path in the stored link")
                    continue
                if not loc_page.url.startswith(f"https://{host}"):
                    await loc_page.goto(home, wait_until="domcontentloaded", timeout=45000)
                    try:
                        await loc_page.wait_for_load_state("networkidle", timeout=8000)
                    except Exception:
                        pass
                st = await loc_page.evaluate("""async (u) => { const r = await fetch(u, {headers:{'Accept':'application/json'}});
                    let j = {}; try { j = await r.json(); } catch (e) {}
                    return [r.status, !!(j && j.jobPostingInfo)]; }""", f"/wday/cxs/{tenant}/{site}{path}")
                code, has = st
                _wd_closure_results[iid] = ("gone", f"HTTP {code}") if code in (404, 410) else \
                    ("alive", "job API still returns the posting") if code == 200 and has else ("error", f"HTTP {code}")
            except Exception as e:
                _wd_closure_results[iid] = ("error", type(e).__name__)
        for it, s in _pending_wd_resolve(results):
            if time.time() - RUN_START > RUN_BUDGET_S - 60 or WD_STATE["limited_streak"] >= WD_BREAKER_STREAK:
                print("  time budget / Workday rate limit: remaining vacancy look-ups deferred to next run")
                break
            try:
                host, tenant, site, home = parse_workday(s["url"])
                if not loc_page.url.startswith(f"https://{host}"):
                    await loc_page.goto(home, wait_until="domcontentloaded", timeout=45000)
                    try:
                        await loc_page.wait_for_load_state("networkidle", timeout=8000)
                    except Exception:
                        pass
                try:
                    det = await b_workday_detail(loc_page, s, it)
                except Exception:
                    await loc_page.wait_for_timeout(2000)
                    det = await b_workday_detail(loc_page, s, it)
                it["_detail"] = det
                if det.get("location"):
                    it["location"] = det["location"]
            except Exception as e:
                print(f"  (vacancy lookup failed for {it['firm']}: {str(e)[:80]})")
        await browser.close()


# --------------------------------------------------------------------------- #
# Notifications
# --------------------------------------------------------------------------- #
def push(title, body, click=None, priority=4, tags=None):
    if not NTFY_TOPIC:
        print(f"[push skipped – no NTFY_TOPIC] {title} | {body} | {click}")
        return
    headers = {"Title": title.encode("utf-8"), "Priority": str(priority)}
    if click:
        headers["Click"] = click
        if "," not in click and ";" not in click:
            headers["Actions"] = f"view, Apply, {click}"
    if tags:
        headers["Tags"] = ",".join(tags)
    if NTFY_TOKEN:
        headers["Authorization"] = f"Bearer {NTFY_TOKEN}"
    for attempt in range(3):
        try:
            r = requests.post(f"{NTFY_SERVER}/{NTFY_TOPIC}", data=body.encode("utf-8"),
                              headers=headers, timeout=20)
            if r.ok:
                return
        except Exception:
            pass
        time.sleep(2 * (attempt + 1))
    print("!! push failed:", title)


KNOWN_ATS_HOSTS = re.compile(r"(myworkdayjobs\.com|myworkdaysite\.com|greenhouse\.io|lever\.co|smartrecruiters\.com|"
                             r"ashbyhq\.com|workable\.com|pinpointhq\.com|recruitee\.com|bamboohr\.com|"
                             r"teamtailor\.com|oraclecloud\.com|icims\.com|eightfold\.ai|tal\.net|taleo\.net|"
                             r"successfactors\.(com|eu)|avature\.net|apptrkr\.io|targetjobs\.co\.uk)$", re.I)


def _regdomain(host):
    parts = host.lower().split(".")
    return ".".join(parts[-3:]) if len(parts) > 2 and parts[-2] in ("co", "com", "org", "ac", "gov") else ".".join(parts[-2:])


FIRM_DOMAINS: dict[str, set] = {}      # firm -> registrable domains of its own sources/careers site (set in main)


def _allowed_host(host, firm):
    host = (host or "").lower().split(":")[0]
    return bool(host) and (bool(KNOWN_ATS_HOSTS.search(host)) or _regdomain(host) in FIRM_DOMAINS.get(firm, set()))


def safe_click(it, check_redirects=True):
    """Strict allowlist for the alert's Apply button: the link must be https AND on a recognised job-board
    platform or one of the employer's own domains (taken from firms.json), and - when checked - its
    redirect destination must be too. Anything else falls back to the employer's board/careers page.
    The monitor never submits anything; the link only opens in the browser."""
    firm = it.get("firm", "")
    src = it.get("src", "")
    src_url = src.split(":", 1)[1] if re.match(r"(page|browser|oleeo|workday|icims|teamtailor):https://", src) else ""
    boards = {"greenhouse": "https://job-boards.greenhouse.io/{}", "lever": "https://jobs.lever.co/{}",
              "ashby": "https://jobs.ashbyhq.com/{}", "smartrecruiters": "https://careers.smartrecruiters.com/{}",
              "workable": "https://apply.workable.com/{}/"}
    kind, _, ident = src.partition(":")
    if not src_url and kind in boards:
        src_url = boards[kind].format(ident)
    fallback = src_url if src_url.startswith("https://") and _allowed_host(urlparse(src_url).netloc, firm) else None
    u = urlparse(it.get("url") or "")
    if u.scheme != "https" or not _allowed_host(u.netloc, firm):
        return fallback
    if check_redirects:
        try:
            r = _session.head(it["url"], allow_redirects=True, timeout=10)
            # every hop of a redirect chain, and the final destination, must be https + allowlisted
            for hop in [getattr(h, "url", "") for h in getattr(r, "history", [])] + [r.url]:
                u2 = urlparse(hop)
                if u2.scheme != "https" or not _allowed_host(u2.netloc, firm):
                    return fallback
        except Exception:
            pass                       # unreachable right now: the original (allowlisted) link is still safe to show
    return it["url"]


ELIGIBILITY_RULES = [
    (r"first[- ]year|1st[- ]year|fresher", "First-year students"),
    (r"penultimate", "Penultimate-year students"),
    (r"final[- ]year|stage de fin", "Final-year students"),
    (r"(?:class of|graduating(?: in)?|(20\d\d) graduates?)\s*(20\d\d)?", None),
    (r"summer associate|master'?s|\bms\b|\bmsc\b|bs/ms", "May be aimed at Master's students – check"),
    (r"women|female|black|social mobility|diversity|lgbt", "Diversity programme – check eligibility"),
]


def eligibility(title):
    """Best-effort eligibility hint from the title. Never used to drop a posting - only shown in alerts."""
    notes = []
    for rx, label in ELIGIBILITY_RULES:
        m = re.search(rx, title, re.I)
        if m:
            if label is None:
                yr = re.findall(r"20\d\d", m.group(0))
                if yr:
                    notes.append(f"Graduating {yr[-1]}")
            else:
                notes.append(label)
    return "; ".join(notes) or "Undergraduates – check year requirements"


ATS_NAMES = {"targetjobs": "targetjobs listing", "wd": "Workday", "gh": "Greenhouse", "oleeo": "Oleeo", "oracle": "Oracle", "sr": "SmartRecruiters",
             "lever": "Lever", "ashby": "Ashby", "workable": "Workable", "pinpoint": "Pinpoint", "tt": "Teamtailor",
             "icims": "iCIMS", "bamboo": "BambooHR", "recruitee": "Recruitee", "page": "careers page",
             "browser": "careers page", "file": "test feed"}


def alert_body(it):
    """Everything needed to decide without opening the link."""
    label = CAT_META[it["cat"]][0]
    loc = it.get("location") or "not stated"
    loc_note = {"uk": "", "unknown": " (⚠️ location unclear – check)"}.get(it.get("uk"), "")
    ats = ATS_NAMES.get(it["id"].split(":", 1)[0], "job board")
    link = urlparse(it.get("_click") or "").netloc
    lines = [it["title"],
             f"📍 {loc}{loc_note}",
             f"🏷️ {label} · 🎓 {eligibility(it['title'])}",
             f"🕒 First detected {NOW.strftime('%H:%M')} UTC on the employer's {ats} · status OPEN"
             + (f" · posted {it['posted'][:10]}" if it.get("posted") and re.match(r"20\d\d-", it["posted"]) else ""),
             "📅 Deadline: see posting (not published in the board listing)",
             f"🔗 {link + ' (verified employer/ATS link)' if link else 'no verified link – open OPEN_NOW.md'}",
             f"✅ CONFIRMED UK via {(it.get('_detail') or {}).get('via', 'board record')}: "
             + "; ".join(it.get("decision_reasons") or [f"title matched '{label}'"])]
    return "\n".join(lines)


def notify_items(new_items):
    by_firm: dict[str, list] = {}
    for it in new_items:
        by_firm.setdefault(it["firm"], []).append(it)
    sent = 0
    for firm, items in sorted(by_firm.items(), key=lambda kv: min(order(i) for i in kv[1])):
        if sent >= MAX_PUSH_PER_RUN:
            rest = sum(len(v) for v in by_firm.values()) - sent
            push("📣 More new openings", f"{rest} more new postings – see OPEN_NOW.md", priority=3)
            break
        if len(items) > 4:
            cats = sorted({CAT_META[i['cat']][0] for i in items})
            lines = "\n".join(f"• {i['title']}" + (f" ({i['location']})" if i['location'] else "") for i in items[:8])
            push(f"{CAT_META[items[0]['cat']][1]} {firm}: {len(items)} new openings",
                 f"{', '.join(cats)}\n{lines}", click=safe_click(items[0]), priority=PRIORITY[min(order(i) for i in items)])
            sent += 1
            continue
        for it in items:
            label, emoji = CAT_META[it["cat"]]
            it["_click"] = safe_click(it)
            prefix = "🔄 Re-opened: " if it.get("reopened") else ""
            push(f"{prefix}{emoji} {firm} – {label}", alert_body(it), click=it["_click"], priority=PRIORITY[order(it)])
            sent += 1


# ntfy priority per category: spring weeks urgent, internships/placements high, events default
PRIORITY = {0: 5, 1: 4, 2: 4, 3: 4, 4: 3, 5: 3}


def order(it):
    return ["spring", "offcycle", "placement", "summer", "event", "graduate"].index(it["cat"])


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
CLOSED_PAGE_RE = re.compile(r"no longer (available|accepting|open)|position has been filled|job (not found|has expired|"
                            r"is closed)|this (job|vacancy|position|opportunity) (is|has) (closed|expired)|"
                            r"page (not found|cannot be found)|applications? (are|is) (now )?closed|vacancy has closed", re.I)


def verify_link(rec):
    """Check a posting's own link before closing it. Returns (verdict, detail):
      'gone'         strong evidence of removal: HTTP 404/410, an explicit closure notice, or a redirect away
                     from the job to a page that no longer shows it
      'alive'        page loads and still shows the posting
      'inconclusive' page loads but can't be confirmed either way (e.g. JavaScript job pages)
      'error'        403 / 429 / 5xx / timeout / connection failure - NEVER evidence of closure
      'deferred'     Workday (Cloudflare blocks plain requests): checked via its job API in the browser stage
    Only 'gone' may close a posting."""
    url = rec.get("url") or ""
    src = rec.get("src") or ""
    if src.startswith("workday:"):
        return "deferred", "workday job API check in browser stage"
    if not url.startswith("http"):
        return "inconclusive", "no link"
    try:
        if src.startswith("greenhouse:") and re.search(r"(\d{6,})", url):
            tok, jid = src.split(":", 1)[1], re.findall(r"(\d{6,})", url)[-1]
            r = _session.get(f"https://boards-api.greenhouse.io/v1/boards/{tok}/jobs/{jid}", timeout=TIMEOUT)
        else:
            r = _session.get(url, timeout=TIMEOUT, allow_redirects=True)
    except Exception as e:
        return "error", f"{type(e).__name__}"
    if r.status_code in (404, 410):
        return "gone", f"HTTP {r.status_code}"
    if r.status_code >= 400:
        return "error", f"HTTP {r.status_code}"
    text = r.text[:400000]
    if CLOSED_PAGE_RE.search(text):
        return "gone", "employer page says closed"
    words = [w for w in re.findall(r"[a-z]{4,}", (rec.get("title") or "").lower())][:6]
    shows = bool(words) and sum(w in text.lower() for w in words) >= max(2, len(words) - 1)
    if shows:
        return "alive", f"HTTP {r.status_code}, posting still on its page"
    moved = urlparse(r.url).path.rstrip("/") != urlparse(url).path.rstrip("/")
    if r.history and moved:
        return "gone", f"redirected away to {urlparse(r.url).path[:60]} and the posting is no longer shown"
    return "inconclusive", f"HTTP {r.status_code}, posting not identifiable on page"


# --------------------------------------------------------------------------- #
# Vacancy-level verification: CONFIRMED UK / NEEDS REVIEW / REJECTED
# --------------------------------------------------------------------------- #
ENRICH_BACKLOG_PER_RUN = int(os.environ.get("ENRICH_BACKLOG_PER_RUN", "40"))
VACANCY_URL_RE = re.compile(r"/jobs?/|/job-|/vacanc|/opp/\d+|gh_jid=|jobs\.lever\.co/|myworkdayjobs|/careers/job|"
                            r"/position|/posting|smartrecruiters\.com/[^/]+/\d|ashbyhq\.com/[^/]+/[0-9a-f-]{8}|"
                            r"/requisition|jobid=|/apply/", re.I)
_NOT_PG = r"(?!\s+of\s+(?:the\s+|their\s+|your\s+|an?\s+)?(?:mba|phd|ph\.d|master|doctora))"
UNDERGRAD_TXT = re.compile(r"\b(undergraduates?|bachelor['’]?s|\bba\b|\bbsc\b|penultimate|first[- ]year" + _NOT_PG +
                           r"|second[- ]year" + _NOT_PG + r"|final[- ]year" + _NOT_PG + r"|currently (studying|enrolled|pursuing) (a|an|your)? ?(degree|bachelor|undergrad)|"
                           r"all degree disciplines|any degree discipline|(graduat\w+|class of) (in )?20(2[6-9]|30))", re.I)
POSTGRAD_TXT = re.compile(r"\b((?:currently )?enrolled in an? (?:phd|ph\.d|ms|msc|master['’]?s|doctoral|mba)(?: or (?:an? )?"
                          r"(?:phd|ph\.d|ms|msc|master['’]?s|doctoral|mba))* (?:program|programme|degree)|"
                          r"mba (students?|candidates?|program\w*)|pursuing (an|a) (mba|phd|ph\.d|doctorate|master)|"
                          r"phd (students?|candidates?)|doctoral (students?|candidates?)|master['’]?s (students?|candidates?|degree) "
                          r"(only|required)|must (be|hold) (enrolled in |pursuing )?(a|an) (mba|phd|master))", re.I)
EXPERIENCE_TXT = re.compile(r"\b(?:minimum (?:of )?|at least )?(\d{1,2})\+?\s*(?:-\s*\d+\s*)?years?'?\s+(?:of\s+)?"
                            r"(?:relevant\s+|professional\s+|post[- ]qualification\s+|industry\s+|work(?:ing)?\s+)?experience", re.I)


def _jsonld_jobs(html_text):
    out = []
    for blob in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html_text or "", re.S | re.I):
        try:
            d = json.loads(blob.strip())
        except Exception:
            continue
        for x in (d if isinstance(d, list) else d.get("@graph", [d]) if isinstance(d, dict) else []):
            if isinstance(x, dict) and "JobPosting" in str(x.get("@type", "")):
                out.append(x)
    return out


def _jsonld_location(job):
    locs = []
    jl = job.get("jobLocation")
    for l in (jl if isinstance(jl, list) else [jl] if jl else []):
        a = (l or {}).get("address", {}) if isinstance(l, dict) else {}
        if isinstance(a, dict):
            c = a.get("addressCountry")
            c = c.get("name", "") if isinstance(c, dict) else (c or "")
            locs.append(", ".join(x for x in [a.get("addressLocality", ""), a.get("addressRegion", ""), c] if x))
    return "; ".join(l for l in locs if l)


def fetch_detail(it):
    """Fetch the individual vacancy record for a non-Workday posting. Never raises."""
    src = it.get("src") or it.get("id", "")
    url = it.get("url") or ""
    kind, _, ident = src.partition(":")
    try:
        if kind in ("greenhouse", "gh"):
            jid = re.findall(r"(\d{6,})", url) or [it["id"].rsplit(":", 1)[-1]]
            d = get(f"https://boards-api.greenhouse.io/v1/boards/{ident}/jobs/{jid[-1]}").json()
            offices = "; ".join(o.get("location") or o.get("name", "") for o in d.get("offices", []))
            return {"via": "greenhouse job API", "location": "; ".join(x for x in [(d.get("location") or {}).get("name", ""), offices] if x),
                    "text": strip_tags(html.unescape(d.get("content", "")))[:20000], "individual": True}
        if kind in ("smartrecruiters", "sr"):
            pid = it["id"].rsplit(":", 1)[-1]
            d = get(f"https://api.smartrecruiters.com/v1/companies/{ident}/postings/{pid}").json()
            loc = d.get("location") or {}
            secs = (d.get("jobAd") or {}).get("sections") or {}
            text = " ".join(strip_tags((v or {}).get("text", "")) for v in secs.values() if isinstance(v, dict))
            return {"via": "smartrecruiters API", "location": ", ".join(x for x in [loc.get("city"), loc.get("country")] if x),
                    "country": loc.get("country", ""), "text": text[:20000], "individual": True}
        if kind == "oracle":
            host, site = ident.split("/", 1) if "/" in ident else (ident, "")
            m_ = re.search(r"https://([^/]+)/hcmUI/CandidateExperience/[a-z]+/sites/([^/]+)/job/(\d+)", url)
            if m_:
                host, site, rid = m_.groups()
                d = get(f"https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails?expand=all&onlyData=true"
                        f"&finder=ById;Id=%22{rid}%22,siteNumber={site}", headers={"Accept": "application/json"}).json()
                x = (d.get("items") or [{}])[0]
                locs = [x.get("PrimaryLocation", "")] + [l.get("Name", "") for l in x.get("secondaryLocations") or [] if isinstance(l, dict)]
                text = " ".join(strip_tags(x.get(k) or "") for k in ("ExternalDescriptionStr", "ExternalQualificationsStr",
                                                                         "ExternalResponsibilitiesStr"))
                return {"via": "oracle job API", "location": "; ".join(l for l in locs if l),
                        "country": x.get("PrimaryLocationCountry", ""), "text": text[:20000], "individual": bool(x)}
        if not url.startswith("http"):
            return {"via": "none", "individual": False}
        r = _session.get(url, timeout=TIMEOUT, allow_redirects=True)
        if r.status_code >= 400:
            return {"via": f"page HTTP {r.status_code}", "individual": False, "error": True}
        jobs = _jsonld_jobs(r.text)
        if jobs:
            j = jobs[0]
            return {"via": "schema.org JobPosting", "location": _jsonld_location(j),
                    "text": strip_tags(html.unescape(str(j.get("description", ""))))[:20000], "individual": True}
        body = strip_tags(re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", r.text, flags=re.S | re.I))
        body = " ".join(body.split())[:20000]
        locm = re.findall(r"(?:location|office|based in)s?\s*[:\-]\s*([A-Z][\w ,()/&-]{2,60})", body)
        same_page = urlparse(r.url).path.rstrip("/") == urlparse(it.get("page_url") or "").path.rstrip("/")
        individual = bool(VACANCY_URL_RE.search(r.url)) and not same_page
        return {"via": "vacancy page text" if individual else "careers page", "location": "; ".join(locm[:3]),
                "text": body, "individual": individual}
    except Exception as e:
        return {"via": f"lookup failed ({type(e).__name__})", "individual": False, "error": True}


def decide(it, detail, scraped):
    """CONFIRMED (alert now) / NEEDS_REVIEW (review digest) / REJECTED (kept with reason, not alerted)."""
    reasons = []
    title = it.get("title", "")
    text = (detail or {}).get("text", "") or ""
    # 1) location: board record first, then the vacancy record
    loc_board = location_status(it.get("location", ""), title)
    dloc = (detail or {}).get("location", "") + ("; " + detail["country"] if (detail or {}).get("country") else "")
    loc_detail = uk_status(dloc) if dloc.strip("; ") else "unknown"
    if loc_detail == "uk" or (loc_board == "uk" and loc_detail != "non-uk"):
        loc = "uk"
    elif loc_detail == "non-uk" and loc_board != "uk":
        loc = "non-uk"
    else:
        loc = "unknown"
    if loc == "non-uk":
        return "REJECTED", [f"vacancy record location is outside the UK ({dloc[:60]})"], loc
    # 2) eligibility
    ug = bool(UNDERGRAD_TXT.search(title + " " + text))
    pg = bool(POSTGRAD_TXT.search(text)) or bool(re.search(r"\bmasters?'?s?\b.*\b(only|students)\b|current master", title, re.I))
    yrs = [int(x) for x in EXPERIENCE_TXT.findall(text)]
    if pg and not ug:
        return "REJECTED", ["postgraduate-only (Master's/MBA/PhD) per vacancy text"], loc
    if yrs and max(yrs) >= 2 and not ug and not re.search(r"\bintern|placement|insight|spring|student", title, re.I):
        return "REJECTED", [f"experienced hire ({max(yrs)}+ years required)"], loc
    if pg and ug:
        reasons.append("open to undergraduates and postgraduates")
    if re.search(r"summer associate", title, re.I) and not ug:
        reasons.append("'Summer Associate' - may be postgraduate; check eligibility")
    if yrs and max(yrs) >= 2:
        reasons.append(f"vacancy text mentions {max(yrs)}+ years' experience - check")
    # 3) individual vacancy vs careers-page heading
    if scraped and not (detail or {}).get("individual"):
        return "NEEDS_REVIEW", ["careers-page text, not a confirmed individual vacancy"] + reasons, loc
    if loc != "uk":
        return "NEEDS_REVIEW", ["location not stated on the board or vacancy page"] + reasons, loc
    if any("check" in r for r in reasons):
        return "NEEDS_REVIEW", reasons, loc
    return "CONFIRMED", reasons or ["UK location and programme confirmed"], loc


def set_status(rec, new, reason, evidence=None, at=None):
    """Every status transition is recorded with time, reason and evidence."""
    at = at or NOW.isoformat(timespec="seconds")
    old = rec.get("status")
    if old == new and not evidence:
        return
    rec.setdefault("history", []).append({"at": at, "from": old, "to": new, "reason": reason, **({"evidence": evidence} if evidence else {})})
    rec["history"] = rec["history"][-30:]
    rec["status"] = new
    if new == "CLOSED":
        rec["closed_at"] = at
    else:
        rec.pop("closed_at", None)


REVIEW_DIGEST_HOURS = float(os.environ.get("REVIEW_DIGEST_HOURS", "3"))


def review_digest(seen):
    """Uncertain postings (location / eligibility / careers-page text) go into one low-priority digest."""
    q = seen.get("review_queue", {})
    last = seen.get("ops", {}).get("review_digest_at", "")
    due = not last or (NOW - dt.datetime.fromisoformat(last)).total_seconds() >= REVIEW_DIGEST_HOURS * 3600 - 120
    items = [seen["items"][k] for k in q if k in seen["items"] and seen["items"][k].get("status") != "CLOSED"]
    if not items or not due:
        return
    items.sort(key=lambda r: (["spring", "offcycle", "placement", "summer", "event", "graduate"].index(r.get("cat", "summer")), r["firm"]))
    lines = [f"• {CAT_META[r['cat']][1]} {r['firm']}: {r['title'][:70]} – {'; '.join(r.get('decision_reasons', []))[:70]}"
             for r in items[:10]]
    push(f"🗂️ {len(items)} postings need a quick review", "\n".join(lines) + ("\n…see OPEN_NOW.md" if len(items) > 10 else ""),
         priority=2, tags=["mag"])
    seen.setdefault("ops", {})["review_digest_at"] = NOW.isoformat(timespec="seconds")
    seen["review_queue"] = {}


def healthcheck(suffix="", body=""):
    if not HEALTHCHECK_URL:
        return
    try:
        requests.post(HEALTHCHECK_URL + suffix, data=body.encode()[:10000], timeout=10)
    except Exception:
        pass


def reliability_alerts(seen, health, firms, n_src, n_ok):
    """Push operational alerts: system-wide degradation, key firm feeds down, and a once-a-day digest."""
    now_s = NOW.isoformat(timespec="seconds")
    alerts = seen.setdefault("ops", {})
    failed = n_src - n_ok
    if n_src and failed / n_src > DEGRADED_SHARE:
        last = alerts.get("degraded", "")
        if not last or (NOW - dt.datetime.fromisoformat(last)).total_seconds() > 6 * 3600:
            push("⚠️ Monitor degraded", f"{failed} of {n_src} sources failed this run ({failed / n_src:.0%}). "
                 f"Alerts may be missed until this recovers – see STATUS.md.", priority=4, tags=["warning"])
            alerts["degraded"] = now_s
    down_now = []
    for k, h in health.items():
        if h.get("firm") in KEY_FIRMS and h.get("fails", 0) == KEY_FIRM_DOWN_RUNS:
            down_now.append(h["firm"])
    if down_now:
        push("⚠️ Feed down: " + ", ".join(sorted(set(down_now))[:5]),
             "No successful check for about an hour. New postings from these firms may be delayed – see STATUS.md.",
             priority=3, tags=["warning"])
    today = NOW.strftime("%Y-%m-%d")
    if os.environ.get("DAILY_DIGEST", "1") == "1" and NOW.hour >= 7 and alerts.get("digest_day") != today:
        failing = [h for h in health.values() if h.get("fails")]
        key_failing = sorted({h["firm"] for h in failing if h.get("firm") in KEY_FIRMS})
        open_n = sum(1 for v in seen["items"].values() if v.get("status") == "OPEN")
        yday = (NOW - dt.timedelta(days=1)).isoformat()
        new_24h = sum(1 for v in seen["items"].values() if not v.get("baseline") and v.get("first_seen", "") > yday)
        push("📊 Daily monitor check",
             f"{open_n} UK programmes open · {new_24h} new in the last 24h · {len(failing)} sources failing"
             + (f" (key firms: {', '.join(key_failing)})" if key_failing else ""), priority=2, tags=["bar_chart"])
        alerts["digest_day"] = today


def load_json(p, default):
    try:
        return json.loads(p.read_text())
    except Exception:
        return default


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--test-push", action="store_true")
    ap.add_argument("--all", action="store_true", help="also run the slow careers-page sources now")
    ap.add_argument("--dump", default="", help="write current matches to this JSON file")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--browser-workers", type=int, default=4)
    args = ap.parse_args()

    if args.test_push:
        push("✅ Monitor test", "If you can see this, phone alerts are working.",
             click="https://github.com", priority=4, tags=["white_check_mark"])
        return

    firms = json.loads(FIRMS_FILE.read_text())
    if args.only:
        firms = [f for f in firms if args.only.lower() in f["name"].lower()]

    seen = load_json(SEEN_FILE, {"items": {}, "baselined_sources": []})
    seen.setdefault("items", {})
    baselined = set(seen.setdefault("baselined_sources", []))
    health = load_json(HEALTH_FILE, {})

    def health_cb(key, firm, ok, msg, secs):
        h = health.setdefault(key, {"firm": firm, "fails": 0})
        h.update(firm=firm, last_run=NOW.isoformat(timespec="seconds"), msg=msg, secs=round(secs, 1))
        if ok:
            h["fails"], h["last_ok"] = 0, NOW.isoformat(timespec="seconds")
        else:
            h["fails"] = h.get("fails", 0) + 1

    snapshot = load_json(SNAPSHOT_FILE, {})
    # Slow tier is spread over SLOW_BUCKETS consecutive runs (each careers page every ~30 min) so every
    # run carries a similar load. A brand-new state (first run) checks everything to build the baseline.
    import zlib
    run_no = seen.get("run_counter", 0) + 1
    bucket = run_no % SLOW_BUCKETS
    first_run = not seen.get("baselined_sources")
    run_slow = True
    def slow_due(key):
        return args.all or first_run or zlib.crc32(key.encode()) % SLOW_BUCKETS == bucket
    print(f"run #{run_no}: careers-page bucket {bucket + 1}/{SLOW_BUCKETS}" + (" (all)" if args.all or first_run else ""))
    for f in firms:
        doms = {_regdomain(urlparse(x).netloc) for x in [f.get("careers", "")] +
                [s.get("url") or s.get("path") or "" for s in f.get("sources", [])] if x.startswith("http")}
        FIRM_DOMAINS[f["name"]] = {d for d in doms if d}
    UNIVERSE_NAMES.update(re.sub(r"[^a-z0-9]", "", f["name"].lower().replace("&", "and")) for f in firms
                          if f.get("origin") != "aggregator")
    req_jobs, br_jobs = [], []
    for f in firms:
        for s in f.get("sources", []):
            if s.get("disabled"):
                continue
            if s["type"] in SLOW_TYPES and not s.get("via") and not slow_due(source_key(s)):
                continue
            (br_jobs if s["type"] in BROWSER_TYPES else req_jobs).append((f["name"], s))

    results = []  # (firm, source, items, page|None)

    def run_req(job):
        firm, s = job
        t0 = time.time()
        try:
            items = fetch_with_backoff(firm, s)
            note = (s["_partial"] + " - " if s.get("_partial") else "") + f"{len(items)} items"
            health_cb(source_key(s), firm, True, note, time.time() - t0)
            return (firm, s, items, None)
        except Exception as e:
            health_cb(source_key(s), firm, False, f"{type(e).__name__}: {str(e)[:160]}", time.time() - t0)
            return None

    t0 = time.time()
    with cf.ThreadPoolExecutor(args.workers) as ex:
        for res in ex.map(run_req, req_jobs):
            if res:
                results.append(res)
    print(f"requests sources: {len(req_jobs)} in {time.time()-t0:.0f}s")

    # Filter function shared by browser stage (needs to know which WD items need location look-ups)
    def candidates(res_list):
        for firm, s, items, _p in res_list:
            for it in items:
                cat = classify(it["title"])
                if not cat:
                    continue
                it["cat"] = cat
                it["uk"] = location_status(it["location"], it["title"])
                yield it, s

    global _pending_wd_resolve

    def _pending(res_list):
        """Workday postings that need their vacancy record: every new candidate (for the alert decision),
        then a backlog of existing ones without a decision yet."""
        new, backlog = [], []
        for it, s in candidates([r for r in res_list if r[1]["type"] == "workday"]):
            if not it.get("_wdpath") or it["uk"] == "non-uk":
                continue
            rec = seen["items"].get(it["id"])
            if rec is None:
                new.append((it, s))
            elif not rec.get("decision"):
                backlog.append((it, s))
        return new[:80] + backlog[:ENRICH_BACKLOG_PER_RUN]
    _pending_wd_resolve = _pending

    _wd_closure_checks.clear(); _wd_closure_results.clear()
    _wd_closure_checks.update({k: v for k, v in seen["items"].items() if v.get("wd_check_pending")})
    if br_jobs and not args.no_browser:
        # least recently checked successfully first, so sources cut off by the time budget or the Workday
        # rate limit go first next run
        br_jobs.sort(key=lambda j: health.get(source_key(j[1]), {}).get("last_ok", ""))
        t1 = time.time()
        asyncio.run(run_browser_sources(br_jobs, results, health_cb, args.browser_workers))
        print(f"browser sources: {len(br_jobs)} in {time.time()-t1:.0f}s")

    # ---- Filter + diff ---------------------------------------------------- #
    rules_fp = rules_fingerprint()
    # Per-source state (fixes: a global "rules changed" switch silenced genuinely new postings for one run, and
    # slow-tier sources skipped that run leaked false "new" alerts afterwards). For each source we keep the rules
    # fingerprint, the reader fingerprint and the (hashed) ids of EVERY posting it listed last time it was read:
    #  - reader code changed  -> that source's next read is a silent baseline (it may now see more postings)
    #  - rules changed only   -> a posting that was already on the board last time but only now matches is added
    #                            silently; a posting that was NOT on the board before is genuinely new and alerts
    src_state = seen.setdefault("src_state", {})
    silent_by_rules = 0
    current, new_items, reopened = {}, [], []
    ok_sources = set()
    def norm_title(firm, title):
        t = re.sub(r"\(opens in new window\)|apply now|[^a-z0-9]+", " ", title.lower())
        return firm.lower() + "|" + " ".join(t.split())
    # same posting seen through two channels (e.g. a firm's Oracle feed and its careers page) alerts once
    # (REJECTED postings are excluded: a rejected New York "Summer Internship" must not hide a new London one)
    known_titles = {norm_title(v["firm"], v["title"]) for v in seen["items"].values()
                    if v.get("status") != "CLOSED" and v.get("decision") != "REJECTED"}
    now_s = NOW.isoformat(timespec="seconds")
    pend = seen.setdefault("pending", {})
    complete_sources = set()      # scanned successfully AND completely (no truncation / failed searches)
    raw_ids = set()                 # every posting id seen on any board this run, matching or not
    for firm, s, items, _ in results:
        key = source_key(s)
        ok_sources.add(key)
        raw_ids.update(it["id"] for it in items)
        if not s.get("_partial"):
            complete_sources.add(key)
        snapshot[key] = []
        prev = src_state.get(key)
        rfp = reader_fingerprint(s["type"])
        reader_changed = bool(prev) and prev.get("reader") != rfp
        # (a source with no stored state yet - e.g. state written before per-source tracking - just starts
        #  tracking now with normal alerting; silencing it would recreate the "missed new posting" gap)
        first_time = key not in baselined or reader_changed
        rules_moved = bool(prev) and prev.get("rules") != rules_fp
        prev_raw = set((prev or {}).get("raw", "").split(",")) if rules_moved else set()
        raw_now = {_h(i["id"]) for i in items}
        if s.get("_partial") and prev and not reader_changed:
            raw_now |= set(prev.get("raw", "").split(",")) - {""}   # a truncated scan must not forget postings
        src_state[key] = {"rules": rules_fp, "reader": rfp, "raw": ",".join(sorted(raw_now))}
        for it in items:
            cat = it.get("cat") or classify(it["title"])
            if not cat:
                continue
            it["cat"] = cat
            it["uk"] = location_status(it["location"], it["title"])
            if UK_ONLY and it["uk"] == "non-uk":
                continue
            it.pop("_wdpath", None)
            it["src"] = key
            current[it["id"]] = it
            snapshot[key].append(it)
            rec = seen["items"].get(it["id"])
            if rec is None:
                was_listed = rules_moved and _h(it["id"]) in prev_raw   # on the board before; only the rules changed
                scraped = s["type"] in ("page", "browser")
                if scraped and not first_time and not was_listed and it["id"] not in pend:
                    # careers pages can render partially: only alert once seen on 2 consecutive runs
                    pend[it["id"]] = now_s
                    continue
                pend.pop(it["id"], None)
                silent_by_rules += was_listed
                seen["items"][it["id"]] = {
                    "firm": firm, "title": it["title"], "url": it["url"], "location": it["location"],
                    "cat": cat, "src": key, "first_seen": now_s, "baseline": first_time or was_listed,
                    "status": "OPEN", "last_verified": now_s, "misses": 0,
                    "history": [{"at": now_s, "from": None, "to": "OPEN", "reason": f"first seen on {key.split(':')[0]}"}],
                }
                nt = norm_title(firm, it["title"])
                if was_listed:
                    pass
                elif not first_time and nt not in known_titles:
                    new_items.append(it)
                elif not first_time:
                    seen["items"][it["id"]]["duplicate_of_title"] = True
                known_titles.add(nt)
            else:
                # re-opened after being closed for a day or more -> alert again
                if rec.get("status") == "CLOSED" and rec.get("closed_at", now_s) < \
                        (NOW - dt.timedelta(hours=REOPEN_AFTER_HOURS)).isoformat():
                    it["reopened"] = True
                    reopened.append(it)
                if rec.get("url") != it["url"]:
                    rec["url_changed_at"] = now_s
                if rec.get("status") != "OPEN":
                    set_status(rec, "OPEN", "seen again on its board" + (" (re-opened)" if it.get("reopened") else ""))
                rec.update(last_verified=now_s, misses=0, src=key, url=it["url"],
                           title=it["title"], location=it["location"], cat=cat)
                rec.pop("wd_check_pending", None)
        if first_time:
            baselined.add(key)

    # Closure rule. A posting only accumulates a miss when its source was scanned successfully AND completely
    # this run (failed, skipped, truncated or partially failed scans never count). After CLOSE_AFTER_MISSES
    # consecutive misses its own link is checked: a live link keeps it UNVERIFIED ("off the board but link
    # still works", e.g. unlisted postings); a dead link or no positive signal closes it. Evidence is stored.
    to_verify = []
    wd_results = dict(_wd_closure_results)            # filled by the browser stage (Workday job API)
    for iid, rec in seen["items"].items():
        if iid in current or rec.get("status") == "CLOSED":
            continue
        if iid in raw_ids:
            # still on its board but no longer passes the detection rules (rules tightened) - not a closure
            if rec.get("decision") != "REJECTED" or "no longer matches" not in " ".join(rec.get("decision_reasons", [])):
                rec.update(decision="REJECTED", decision_reasons=["still on the board but no longer matches the detection rules"],
                           decided_at=now_s)
                rec.setdefault("history", []).append({"at": now_s, "from": rec.get("status"), "to": rec.get("status"),
                                                      "reason": "decision -> REJECTED: no longer matches detection rules"})
            rec["misses"] = 0
            continue
        if rec.get("src") in complete_sources:
            rec["misses"] = rec.get("misses", 0) + 1
            if rec["misses"] >= CLOSE_AFTER_MISSES and (rec["misses"] - CLOSE_AFTER_MISSES) % CLOSE_AFTER_MISSES == 0:
                to_verify.append(rec)                  # check after 3, 6, 9... complete-scan misses
        if iid in wd_results:
            rec["_wd_verdict"] = wd_results[iid]
    def apply(rec, verdict, detail):
        ev = {"complete_scan_misses": rec.get("misses", 0), "link_check": verdict, "detail": detail}
        if verdict == "gone":
            set_status(rec, "CLOSED", "absent from 3+ complete scans and removal verified", ev)
        elif verdict == "deferred":
            rec["wd_check_pending"] = True
            set_status(rec, "UNVERIFIED", "absent from complete scans; Workday job check scheduled", ev)
        else:
            set_status(rec, "UNVERIFIED", {"alive": "off the board listing but its own page is still live",
                                           "inconclusive": "off the board listing; removal not verified",
                                           "error": "off the board listing; link unreachable (not closure evidence)"}
                       .get(verdict, verdict), ev)
    with cf.ThreadPoolExecutor(8) as ex:
        for rec, (verdict, detail) in zip(to_verify, ex.map(verify_link, to_verify)):
            apply(rec, verdict, detail)
    for iid, rec in seen["items"].items():
        if "_wd_verdict" in rec:
            v, d = rec.pop("_wd_verdict")
            rec.pop("wd_check_pending", None)
            if iid not in current and rec.get("status") != "CLOSED":
                apply(rec, v, "Workday job API: " + d)

    # Sources skipped this run (slow tier) or failing keep their last postings, marked UNVERIFIED
    # once they haven't been confirmed for longer than their tier's expected check interval.
    live_keys = {source_key(s) for f in firms for s in f.get("sources", []) if not s.get("disabled")}
    snapshot = {k: v for k, v in snapshot.items() if k in live_keys}
    for key, items in snapshot.items():
        if key not in ok_sources:
            for it in items:
                current.setdefault(it["id"], it)
    for iid, it in current.items():
        rec = seen["items"].get(iid)
        if not rec:
            continue
        slow = (rec.get("src") or "").split(":", 1)[0] in SLOW_TYPES
        limit = (SLOW_EVERY_MIN * 3 if slow else RUN_EVERY_MIN * 4) * 60
        lv = rec.get("last_verified") or rec.get("first_seen")
        if rec.get("status") == "OPEN" and (NOW - dt.datetime.fromisoformat(lv)).total_seconds() > limit:
            set_status(rec, "UNVERIFIED", "source not checked successfully within its expected interval")
    seen["run_counter"] = run_no
    seen["pending"] = {k: v for k, v in pend.items() if k in current}

    # prune things closed/unseen for 400 days
    cutoff = (NOW - dt.timedelta(days=400)).isoformat()
    seen["items"] = {k: v for k, v in seen["items"].items()
                     if (v.get("last_verified") or v.get("first_seen")) > cutoff}
    seen["baselined_sources"] = sorted(baselined)
    seen["rules_fp"] = rules_fp
    seen["src_state"] = {k: v for k, v in src_state.items() if k in {source_key(x) for f in firms for x in f.get("sources", [])}}

    # ---- Vacancy-level verification: CONFIRMED / NEEDS_REVIEW / REJECTED ---------------------------- #
    backlog = [it for iid, it in current.items() if iid in seen["items"] and not seen["items"][iid].get("decision")
               and not iid.startswith("wd:") and it not in new_items][:ENRICH_BACKLOG_PER_RUN]
    todo = [it for it in new_items + reopened + backlog]
    for it in todo:
        it.setdefault("src", "")
        if it["src"].startswith(("page:", "browser:")):
            it["page_url"] = it["src"].split(":", 1)[1]
    need_fetch = [it for it in todo if "_detail" not in it and not it["id"].startswith("wd:")]
    with cf.ThreadPoolExecutor(8) as ex:
        for it, det in zip(need_fetch, ex.map(fetch_detail, need_fetch)):
            it["_detail"] = det
    wd_backlog = [it for iid, it in current.items() if iid.startswith("wd:") and "_detail" in it
                  and iid in seen["items"] and not seen["items"][iid].get("decision")]
    confirmed, review_new = [], []
    for it in todo + wd_backlog:
        det = it.get("_detail") or {"via": "no vacancy record", "individual": False}
        decision, reasons, loc = decide(it, det, scraped=it["src"].startswith(("page:", "browser:")))
        it["decision"], it["decision_reasons"], it["uk"] = decision, reasons, {"uk": "uk", "unknown": "unknown"}.get(loc, "non-uk")
        rec = seen["items"].get(it["id"])
        if rec is not None:
            rec.update(decision=decision, decision_reasons=reasons, decided_at=now_s, eligibility=eligibility(it["title"]),
                       vacancy_record=det.get("via"), vacancy_location=(det.get("location") or "")[:200])
        if it in new_items or it in reopened:
            (confirmed if decision == "CONFIRMED" else review_new if decision == "NEEDS_REVIEW" else []).append(it)
    for it in review_new:
        seen.setdefault("review_queue", {})[it["id"]] = now_s
    print(f"decisions this run: {len(confirmed)} confirmed alerts, {len(review_new)} to review, "
          f"{sum(1 for it in new_items + reopened if it.get('decision') == 'REJECTED')} rejected; backlog decided {len(backlog) + len(wd_backlog)}")

    print(f"\nmatching UK postings live now: {len(current)} | NEW this run: {len(new_items)}")
    for it in sorted(new_items, key=order):
        print(f"  NEW {CAT_META[it['cat']][1]:<22} {it['firm']:<28} {it['title'][:70]} | {it['location'][:40]} | {it['url']}")

    if args.dump:
        Path(args.dump).write_text(json.dumps(list(current.values()), indent=0, ensure_ascii=False))
    if args.dry_run:
        bad = [(k, h) for k, h in health.items() if h.get("fails")]
        print(f"\nsource errors: {len(bad)}")
        for k, h in bad[:80]:
            print("  ERR", h["firm"], k, h.get("msg"))
        return

    notify_items(confirmed)                  # CONFIRMED UK -> immediate alerts
    review_digest(seen)                      # NEEDS REVIEW -> low-priority digest every REVIEW_DIGEST_HOURS
    if silent_by_rules:
        push("🔧 Detection rules updated", f"{silent_by_rules} postings that were already open now match the updated "
             f"rules; they were added to OPEN_NOW.md without individual alerts.", priority=2)
    if NTFY_TOPIC and not seen.get("live_announced") and len(baselined) > 50:
        n_spring = sum(1 for i in current.values() if i["cat"] == "spring")
        push("✅ Early-careers monitor is live",
             f"Watching {len(firms)} firms. {len(current)} UK programmes are open right now "
             f"({n_spring} spring weeks/insights) – see OPEN_NOW.md. "
             f"From now on you'll get an alert the moment a new one appears.", priority=3,
             tags=["white_check_mark"])
        seen["live_announced"] = NOW.isoformat(timespec="seconds")
    STATE_DIR.mkdir(exist_ok=True)
    SEEN_FILE.write_text(json.dumps(seen, indent=0, sort_keys=True, ensure_ascii=False))
    SNAPSHOT_FILE.write_text(json.dumps(snapshot, indent=0, sort_keys=True, ensure_ascii=False))
    HEALTH_FILE.write_text(json.dumps(health, indent=0, sort_keys=True, ensure_ascii=False))
    runs = load_json(RUNS_FILE, [])
    n_src = len(req_jobs) + len(br_jobs) - len(BROWSER_NOT_REACHED)
    runs.append({"start": now_s, "secs": round(time.time() - T_START, 1), "sources": n_src,
                 "failed_sources": n_src - len(ok_sources), "new": len(new_items), "slow_tier": run_slow,
                 "not_reached": len(BROWSER_NOT_REACHED)})
    runs = runs[-3000:]
    RUNS_FILE.write_text(json.dumps(runs, separators=(",", ":")))
    reliability_alerts(seen, health, firms, n_src, len(ok_sources))
    SEEN_FILE.write_text(json.dumps(seen, indent=0, sort_keys=True, ensure_ascii=False))
    write_open_now(current, seen)
    write_status(firms, health, runs)
    write_inventory(firms, health, snapshot)


def _fmt(ts):
    return ts[:16].replace("T", " ") if ts else ""


def write_open_now(current, seen):
    rows = []
    for iid, it in current.items():
        meta = seen["items"].get(iid, {})
        rows.append((meta.get("first_seen", ""), it, meta))
    n_unv = sum(1 for _, _, m in rows if m.get("status") == "UNVERIFIED")
    lines = [f"# Open now ({len(rows)} UK early-careers postings)", "",
             f"_Updated {NOW.strftime('%d %b %Y %H:%M')} UTC. Newest first. **OPEN** = confirmed on the employer's "
             f"board in its latest check; **UNVERIFIED** = its source couldn't be checked recently "
             f"({n_unv} postings) – treat with care. 'baseline' = already open when monitoring started._", ""]
    main_rows = [r for r in rows if r[2].get("decision") not in ("NEEDS_REVIEW", "REJECTED")]
    for key in ["spring", "offcycle", "placement", "summer", "event", "graduate"]:
        group = sorted([r for r in main_rows if r[1]["cat"] == key], key=lambda r: r[0], reverse=True)
        if not group:
            continue
        label, emoji = CAT_META[key]
        lines += [f"## {emoji} {label} ({len(group)})", "",
                  "| First seen | Status | Last verified | Firm | Programme | Location |", "|---|---|---|---|---|---|"]
        for fs, it, meta in group:
            when = "baseline" if meta.get("baseline") else _fmt(fs) or "pending"
            t = it["title"].replace("|", "/")
            loc = it["location"].replace("|", "/")[:60] + (" ⚠️ check" if it.get("uk") == "unknown" else "")
            dec = {"CONFIRMED": " ✅"}.get(meta.get("decision"), "")
            lines.append(f"| {when} | {meta.get('status', 'PENDING')}{dec} | {_fmt(meta.get('last_verified'))} | "
                         f"{it['firm']} | [{t}]({it['url']}) | {loc} |")
        lines.append("")
    for dec, head in (("NEEDS_REVIEW", "🗂️ Needs review (uncertain location / eligibility / careers-page text)"),
                      ("REJECTED", "🚫 Rejected by the vacancy check (kept for audit, not alerted)")):
        group = sorted([r for r in rows if r[2].get("decision") == dec], key=lambda r: r[0], reverse=True)
        if group:
            lines += [f"## {head} ({len(group)})", "", "| First seen | Firm | Programme | Reason |", "|---|---|---|---|"]
            for fs, it, meta in group:
                why = "; ".join(meta.get("decision_reasons", []))[:110].replace("|", "/")
                lines.append(f"| {_fmt(fs) or 'baseline'} | {it['firm']} | [{it['title'].replace('|', '/')}]({it['url']}) | {why} |")
            lines.append("")
    lines.append("✅ = CONFIRMED UK by the vacancy check. Unmarked = not yet checked (checked gradually, newest first).")
    week = (NOW - dt.timedelta(days=7)).isoformat()
    closed = sorted([m for m in seen["items"].values() if m.get("status") == "CLOSED" and m.get("closed_at", "") > week],
                    key=lambda m: m["closed_at"], reverse=True)
    if closed:
        lines += [f"## ❌ Closed in the last 7 days ({len(closed)})", "", "| Closed | Firm | Programme |", "|---|---|---|"]
        for m in closed:
            lines.append(f"| {_fmt(m['closed_at'])} | {m['firm']} | {m['title'].replace('|', '/')} |")
    OPEN_NOW_FILE.write_text("\n".join(lines) + "\n")


COVERAGE_METHOD = {
    "greenhouse": "full listing (API)", "lever": "full listing (API)", "ashby": "full listing (API)",
    "smartrecruiters": "full listing (API)", "workable": "full listing (API)", "pinpoint": "full listing (API)",
    "recruitee": "full listing (API)", "bamboohr": "full listing (API)", "teamtailor": "full listing (RSS)",
    "oleeo": "full listing (all job boards)", "workday": "keyword searches, adaptive paging (not an exhaustive crawl)",
    "oracle": "keyword searches (not an exhaustive crawl)", "icims": "keyword searches (not an exhaustive crawl)",
    "eightfold": "keyword searches", "janestreet": "full listing (API)", "targetjobs": "full listing (all Load More pages)", "amazon": "keyword searches (API)",
    "page": "single careers page", "browser": "single careers page (rendered)",
    "file": "test feed"}


def tier_of(s):
    return "slow (45 min)" if s["type"] in SLOW_TYPES and not s.get("via") else "fast (15 min)"


def write_inventory(firms, health, snapshot):
    """INVENTORY.csv: one row per source - the single record behind every coverage number."""
    import csv
    with open(INVENTORY_FILE, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["firm_id", "firm", "origin", "source_type", "source", "tier", "coverage_method", "status",
                    "consecutive_fails", "last_ok", "last_message", "uk_postings_now"])
        for i, f in enumerate(firms, 1):
            if not f.get("sources"):
                w.writerow([i, f["name"], f.get("origin", ""), "", "", "", "", "NO SOURCE", "", "", "", 0])
            for s in f.get("sources", []):
                k = source_key(s)
                h = health.get(k, {})
                st = "NOT YET RUN" if not h else ("BLOCKED" if h.get("fails") and "BlockedError" in h.get("msg", "") else
                                                  "FAILING" if h.get("fails") else
                                                  "TRUNCATED" if "TRUNCATED" in h.get("msg", "") else
                                                  "PARTIAL" if "PARTIAL" in h.get("msg", "") else "OK")
                msg = h.get("msg", "")
                if s.get("disabled"):
                    st, msg = "DISABLED", s.get("disabled_reason", "")
                w.writerow([i, f["name"], f.get("origin", ""), s.get("via") or s["type"], k.split(":", 1)[1], tier_of(s),
                            COVERAGE_METHOD.get(s["type"], ""), st, h.get("fails", ""), h.get("last_ok", ""), msg, len(snapshot.get(k, []))])


def pct(vals, p):
    if not vals:
        return 0
    v = sorted(vals)
    return v[min(len(v) - 1, int(round(p / 100 * (len(v) - 1))))]


def write_status(firms, health, runs):
    from collections import Counter
    srcs = [(f, s) for f in firms for s in f.get("sources", []) if not s.get("disabled")]
    keys = {source_key(s) for _, s in srcs}
    failing = sorted([(h.get("fails", 0), k, h) for k, h in health.items() if k in keys and h.get("fails")
                      and "BlockedError" not in h.get("msg", "")], reverse=True)
    blocked = [(k, h) for k, h in health.items() if k in keys and h.get("fails") and "BlockedError" in h.get("msg", "")]
    trunc = [(k, h) for k, h in health.items() if k in keys and "TRUNCATED" in h.get("msg", "")]
    firm_tier = Counter()
    for f in firms:
        tiers = {tier_of(s) for s in f.get("sources", []) if not s.get("disabled")}
        firm_tier["fast (15 min)" if "fast (15 min)" in tiers else ("slow (45 min)" if tiers else "no source")] += 1
    by_type = Counter(s.get("via") or s["type"] for _, s in srcs)
    recent = [r for r in runs if r["start"] > (NOW - dt.timedelta(days=7)).isoformat()]
    durs = [r["secs"] for r in recent]
    gaps = []
    for a_, b_ in zip(recent, recent[1:]):
        gaps.append((dt.datetime.fromisoformat(b_["start"]) - dt.datetime.fromisoformat(a_["start"])).total_seconds() / 60)
    ok_rate = (1 - sum(r["failed_sources"] for r in recent) / max(1, sum(r["sources"] for r in recent)))
    L = ["# Monitor status", "",
         f"_Last run {NOW.strftime('%d %b %Y %H:%M')} UTC._", "",
         "## Coverage (computed from INVENTORY.csv)", "",
         f"- **{len(firms)} firms**, **{len(srcs)} sources**",
         f"- Firms by fastest tier: " + ", ".join(f"{k}: **{v}**" for k, v in sorted(firm_tier.items())),
         f"- Sources by type: " + ", ".join(f"{k} {v}" for k, v in by_type.most_common()),
         f"- Sources failing now: **{len(failing)}** · blocked by bot protection: **{len(blocked)}** · "
         f"searches truncated: **{len(trunc)}**", "",
         "## Run performance (last 7 days)", "",
         f"- Runs: {len(recent)} · duration P50 {pct(durs, 50):.0f}s · P95 {pct(durs, 95):.0f}s · P99 {pct(durs, 99):.0f}s",
         f"- Gap between runs (min): P50 {pct(gaps, 50):.0f} · P95 {pct(gaps, 95):.0f} · max {max(gaps) if gaps else 0:.0f}",
         f"- Source success rate: {ok_rate:.1%}", ""]
    if failing:
        L += ["## Failing sources", "", "| Firm | Source | Consecutive fails | Last OK | Last error |", "|---|---|---|---|---|"]
        for n, k, h in failing:
            L.append(f"| {h['firm']} | `{k[:70]}` | {n} | {_fmt(h.get('last_ok'))} | "
                     f"{str(h.get('msg', ''))[:90].replace('|', '/')} |")
    if blocked:
        L += ["", "## Blocked by the site's bot protection (NOT monitored - check these firms manually)", ""] + \
             [f"- {h['firm']}: `{k[:90]}`" for k, h in sorted(blocked, key=lambda x: x[1]['firm'])]
    if trunc:
        L += ["", "## Truncated searches (may be missing postings)", ""] + [f"- {h['firm']}: `{k}`" for k, h in trunc]
    STATUS_FILE.write_text("\n".join(L) + "\n")


_pending_wd_resolve = lambda results: []
_wd_closure_checks: dict = {}        # iid -> rec, Workday postings awaiting a job-API removal check
_wd_closure_results: dict = {}

if __name__ == "__main__":
    import fcntl
    _lock = open(ROOT / ".monitor.lock", "w")
    try:
        fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)      # never two runs at once on the same checkout
    except BlockingIOError:
        sys.exit("another monitor run is in progress - exiting")
    healthcheck("/start")
    try:
        main()
    except Exception:
        healthcheck("/fail", traceback.format_exc())
        raise
    healthcheck("", f"run ok in {time.time() - T_START:.0f}s")
