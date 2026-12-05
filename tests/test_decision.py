"""Vacancy-level decision: CONFIRMED UK / NEEDS_REVIEW / REJECTED."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import monitor as m


def d(title, loc="", detail=None, scraped=False):
    return m.decide({"title": title, "location": loc}, detail or {}, scraped)[0]


def test_board_uk_confirmed():
    assert d("2027 Spring Week", "London", {"individual": True}) == "CONFIRMED"


def test_vacancy_record_resolves_unknown_location():
    assert d("2027 Summer Internship", "3 Locations", {"location": "London; Edinburgh", "individual": True}) == "CONFIRMED"
    assert d("2027 Summer Internship", "3 Locations", {"location": "Singapore; Hong Kong", "individual": True}) == "REJECTED"
    assert d("2027 Summer Internship", "", {"location": "", "country": "United Kingdom", "individual": True}) == "CONFIRMED"


def test_unresolvable_location_goes_to_review_not_discarded():
    assert d("2027 Summer Internship", "2 Locations", {"individual": True}) == "NEEDS_REVIEW"
    assert d("Internship - Five Arrows", "", {"via": "lookup failed", "individual": False}) == "NEEDS_REVIEW"


def test_postgraduate_and_experienced():
    assert d("2027 Summer Internship", "London", {"text": "Open to MBA candidates in their first year of the MBA program.",
                                                  "individual": True}) == "REJECTED"
    mixed = {"text": "Open to penultimate-year undergraduates and Master's students.", "individual": True}
    assert d("2027 Summer Internship", "London", mixed) == "CONFIRMED"
    assert d("2027 Analyst Programme Associate", "London", {"text": "Minimum 5 years of relevant experience", "individual": True}) == "REJECTED"
    assert d("2027 Summer Associate", "London", {"text": "", "individual": True}) == "NEEDS_REVIEW"


def test_careers_page_heading_vs_individual_vacancy():
    assert d("Spring Insight Programme 2027", "", {"individual": False}, scraped=True) == "NEEDS_REVIEW"
    assert d("Spring Insight Programme 2027", "", {"location": "London", "individual": True}, scraped=True) == "CONFIRMED"


def test_jsonld_parsing():
    html_ = ('<script type="application/ld+json">{"@type":"JobPosting","title":"Spring Week",'
             '"jobLocation":{"@type":"Place","address":{"addressLocality":"London","addressCountry":"GB"}},'
             '"description":"For penultimate year students"}</script>')
    jobs = m._jsonld_jobs(html_)
    assert jobs and m._jsonld_location(jobs[0]) == "London, GB"
