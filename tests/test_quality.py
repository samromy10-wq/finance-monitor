"""Quality gates. Run with: python -m pytest -q tests"""
import json, sys
from pathlib import Path
import pytest
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import monitor as m
from eval_classifier import evaluate


@pytest.mark.parametrize("path", ["labelled_titles_dev.jsonl", "labelled_titles_heldout.jsonl"])
def test_classifier_precision_recall(path):
    prec, rec = evaluate(str(HERE / path))
    assert prec >= 0.98, f"precision {prec:.1%} < 98%"
    assert rec >= 0.95, f"recall {rec:.1%} < 95%"


def test_location_filter_never_drops_uk():
    rows = [json.loads(l) for l in open(HERE / "labelled_locations.jsonl")]
    dropped = [r for r in rows if r["truth"] != "non-uk" and m.location_status(r["location"], r["title"]) == "non-uk"]
    foreign = [r for r in rows if r["truth"] == "non-uk"]
    kept = [r for r in foreign if m.location_status(r["location"], r["title"]) != "non-uk"]
    assert not dropped, dropped
    assert len(kept) / len(foreign) <= 0.03, kept


# Every bug found so far stays fixed.
REGRESSIONS_NOT_PROGRAMMES = [
    "Product Engineer – Java Spring Boot", "Backend Developer - Java/Spring Boot", "Spring sale - Prime Membership",
    "Visit Spring", "TreasurySpring", "Summer 2027 MBA Internship- MedTech Marketing", "Placement Consultant",
    "Placement Executive - Medical and Life", "Manager I - Placement", "Conference Producer at Retail Insights",
    "2027 PhD Summer Associate, Machine Learning Research", "2027 Internship - Quantitative Researcher (PhD)",
    "2027 | Americas | New York City | Investment Banking | Summer Associate", "FlexUP Technology Replacement Program",
    "Private Placement Associate", "Internal Audit Manager", "Insight Analyst", "Data Insight Manager",
    "Springfield Branch Manager", "Stage Manager", "Graduate Analyst Programme 2027", "FinTech First Year Analyst",
    "Associate Sales Consultant (December 2026 & Spring 2027 Graduates)",
    "2027 Investment Banking Summer Associate Program – Houston, Energy Group", "Conference Agenda Associate at Retail Insights",
    "Groups, Conference and Events Trainee - February 2027", "Testjob Case Competition 2027", "Future Talents Graduate Program",
]
REGRESSIONS_PROGRAMMES = [
    ("2027 U.K Spring Week - London Office", "spring"), ("2027 Spring Insight – Global Markets – London", "spring"),
    ("FutureFocus: Quants 2027", "spring"), ("Off-Cycle Intern - Infrastructure", "offcycle"),
    ("Industrial Placement 2027 - Finance", "placement"), ("Year In Industry Placement - Electronic Engineering Consultant", "placement"),
    ("Systems Engineering Co-op - Summer/Fall 2027", "placement"), ("Working Student / Marketing & Communications", "summer"),
    ("Werkstudent:in Administration (m/w/d)", "summer"), ("Stage H/F - Analyste Produits Structurés – Mars 2027", "summer"),
    ("2027 Investment Banking Summer Internship", "summer"), ("Intern Consultant (all genders)", "summer"),
    ("Spring Into Banking Programme 2027", "spring"), ("Discover EY", "spring"), ("Explore HRT", "spring"),
    ("Meet Millennium", "spring"), ("PIMCO Prep 2027", "spring"), ("QT Connect 2027 - EU/UK", "spring"),
    ("Women's Winternship", "spring"), ("2027 PA Futures – Women in STEM - London", "spring"),
    ("Launchpad Programme - Trading", "spring"), ("Females into Finance 2027", "spring"),
    ("Placement Analyst, 2027", "placement"), ("Finance Placement", "placement"), ("2027 Industry Placement", "placement"),
    ("Summer Financial Analyst 2027", "summer"), ("Summer Associate 2027", "summer"), ("Student Analyst – Real Estate", "summer"),
    ("London Quant Challenge 2026", "event"), ("Moelis Virtual Discovery Series", "event"),
]
SCRAPED_NOT_PROGRAMMES = ["Internships", "Summer internships", "Insight Programmes", "Industrial placements",
                          "info@treasuryspring.com", "Working as a summer intern", "From summer intern to Executive Director",
                          "Knight Frank Early Careers | Graduate Jobs, Internships & Placements", "Internship & Program Perks",
                          "My EDF industrial placement journey", "12-month Placement", "Undergraduate"]
SCRAPED_PROGRAMMES = ["Sheffield Tech Insight Programme", "Actuarial Insight Programme – Apply Now",
                      "UBS Tomorrow's Talent (Spring Insight) Program", "Internship Programme 2027", "Payment Risk Intern"]
LOCATIONS = [("London", "uk"), ("New York, NY", "non-uk"), ("London, Ontario", "non-uk"), ("Cambridge, MA", "non-uk"),
             ("Durham, NC", "non-uk"), ("Cambridge", "uk"), ("New York; London", "uk"), ("2 Locations", "unknown"),
             ("Remote", "unknown"), ("EMEA", "unknown"), ("Remote - US", "non-uk"), ("Newark, New Jersey, us", "non-uk"),
             ("Jersey City, NJ", "non-uk"), ("Edinburgh, Scotland", "uk"), ("Glasgow (GB)", "uk"), ("Manchester, NH", "non-uk"),
             ("Dublin, Ireland", "non-uk"), ("Belfast, Northern Ireland", "uk"), ("GBR-London", "uk")]


@pytest.mark.parametrize("title", REGRESSIONS_NOT_PROGRAMMES)
def test_not_programme(title):
    assert m.classify(title) is None


@pytest.mark.parametrize("title,cat", REGRESSIONS_PROGRAMMES)
def test_programme(title, cat):
    assert m.classify(title) == cat


@pytest.mark.parametrize("text", SCRAPED_NOT_PROGRAMMES)
def test_scraped_not_programme(text):
    assert not m.looks_like_programme(text)


@pytest.mark.parametrize("text", SCRAPED_PROGRAMMES)
def test_scraped_programme(text):
    assert m.looks_like_programme(text)


@pytest.mark.parametrize("loc,want", LOCATIONS)
def test_location(loc, want):
    assert m.uk_status(loc) == want


def test_title_location():
    assert m.location_status("", "2028 Summer Analyst Program - New York, LP Advisory Group") == "non-uk"
    assert m.location_status("", "2027 - Risk - Industrial Placement - London") == "uk"
    assert m.location_status("", "Spring Week 2027 (EMEA)") == "unknown"


def test_apply_link_never_leaves_employer_or_ats():
    m.FIRM_DOMAINS.update({"DB": {"db.com"}, "X": {"x.co.uk"}, "Optiver": {"optiver.com"}})
    bad = {"firm": "DB", "url": "https://evil.example.com/x", "src": "browser:https://careers.db.com/students/"}
    assert m.safe_click(bad, check_redirects=False) == "https://careers.db.com/students/"
    js = {"firm": "X", "url": "javascript:alert(1)", "src": "page:https://x.co.uk/"}
    assert m.safe_click(js, check_redirects=False) == "https://x.co.uk/"
    own = {"firm": "Optiver", "url": "https://www.optiver.com/join-us/jobs/1", "src": "greenhouse:optiverus"}
    assert m.safe_click(own, check_redirects=False) == own["url"]
    ats = {"firm": "DB", "url": "https://db.wd3.myworkdayjobs.com/x", "src": "browser:https://careers.db.com/"}
    assert m.safe_click(ats, check_redirects=False) == ats["url"]
    foreign = {"firm": "Optiver", "url": "https://bit.ly/abc", "src": "greenhouse:optiverus"}
    assert m.safe_click(foreign, check_redirects=False) == "https://job-boards.greenhouse.io/optiverus"
    http = {"firm": "DB", "url": "http://careers.db.com/x", "src": "page:https://careers.db.com/"}
    assert m.safe_click(http, check_redirects=False) == "https://careers.db.com/"


def test_eligibility_hints():
    assert m.eligibility("2027 First Year Insight Programme") == "First-year students"
    assert "Graduating 2028" in m.eligibility("Summer Analyst, Class of 2028")
    assert "Graduating 2029" in m.eligibility("Summer Associate Consultant – 2029 Graduates")
    assert m.eligibility("2027 Summer Internship") == "Undergraduates – check year requirements"


def test_trackr_programme_name_recall():
    """Independent benchmark: Trackr's own programme names (third-party labelled positives)."""
    from eval_trackr_recall import main
    assert main() >= 0.97


def _e2e(path):
    import eval_blind_e2e as e
    rows = [json.loads(l) for l in open(HERE / path)]
    e.ROWS[:] = rows
    return e.main()


def test_blind1_end_to_end():
    """Blind set 1 (employer-disjoint). Used for tuning after its first pass, so this is a regression gate."""
    r = _e2e("labelled_blind_e2e.jsonl")["stage3"]
    assert r["recall"] >= 0.97 and r["precision"] >= 0.90, r


def test_blind2_end_to_end_certification():
    """Blind set 2 (certification set, never tuned on): no alert-worthy posting may be missed, and no UK
    role may be dropped by the location filter."""
    res = _e2e("labelled_blind2_e2e.jsonl")
    assert res["stage3"]["FN"] == 0, res["stage3"]
    assert res["stage2_cm"].get("uk->non-uk", 0) == 0 and res["stage2_cm"].get("unclear->non-uk", 0) == 0


def test_aggregator_finance_filter():
    m.UNIVERSE_NAMES.update({"bdo"})
    assert m.finance_relevant("2027 Audit Industrial Placement programme", "BDO")
    assert m.finance_relevant("Placement - Global Trading - Quantitative Analyst", "Exxonmobil")
    assert not m.finance_relevant("Quantity Surveying Placement - London", "Some Surveyors")
    assert not m.finance_relevant("Medical Governance and Compliance Industrial Placement", "GSK")
    assert not m.finance_relevant("Fashion Internships", "Beyond Academy")
