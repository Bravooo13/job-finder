"""Focus and tiers (jobfinder/tier.py), by the standard in skills/job-triage/references/tiers.md. No personal data."""
from jobfinder import classify, tier

FOCUS = {"job_types": ["internship"], "seasons": ["2027"], "roles": {"main": ["data-science", "quant"], "also": ["finance"]},
         "country": "US", "visa": "friendly", "min_fit": 50, "dream": ["Acme Analytics"], "avoid": ["Bad Corp"]}


def ctx(**kw):
    r = tier.rules()
    c = {"rules": r, "focus": FOCUS, "h1b": {"jane street": 7, "big bank": 900, "meta platforms": 1500}, "longer": {"meta": 1500},
         "postings": {}, "elite": {classify.company_key(n) for names in r["elite"].values() for n in names},
         "known": set(classify.KNOWN), "dream": {classify.company_key("Acme Analytics")}, "avoid": {classify.company_key("Bad Corp")}}
    c.update(kw)
    return c


def job(**kw):
    base = {"title": "Data Science Intern, Summer 2027", "company": "Tiny Startup", "location": "Chicago, IL", "state": "IL",
            "job_type": "internship", "visa": "unknown", "fit": 70, "pay": "", "description": "", "fit_detail": {"track": "data-science"}}
    base.update(kw)
    base["company_key"] = classify.company_key(base["company"])
    return base


def test_focus_filters():
    c = ctx()
    assert tier.in_focus(job(), c)[0]
    assert tier.in_focus(job(job_type="full_time"), c) == (False, "not internship")
    assert not tier.in_focus(job(fit_detail={"track": "marketing"}), c)[0]
    assert tier.in_focus(job(company="Acme Analytics", fit_detail={"track": "marketing"}), c)[0]  # dream company: any role
    assert not tier.in_focus(job(company="Bad Corp"), c)[0]
    assert not tier.in_focus(job(visa="no_sponsorship"), c)[0]
    assert not tier.in_focus(job(fit=40), c)[0]
    assert not tier.in_focus(job(title="Data Science Intern, Summer 2026"), c)[0]
    assert not tier.in_focus(job(title="2028 Investment Analyst Summer Internship"), c)[0]
    assert tier.in_focus(job(title="Class of 2028 Analyst Intern"), c)[0]
    assert not tier.in_focus(job(location="London, UK", state=None), c)[0]
    assert not tier.in_focus(job(title="Data Intern - Brazil", location="", state=None), c)[0]
    assert tier.in_focus(job(location="Remote - US", state=None), c)[0]
    assert not tier.in_focus(job(location="Singapore, Central, Singapore", state=None), c)[0]
    assert not tier.in_focus(job(location="London, UK; Brussels, Belgium", state="WI"), c)[0]
    assert tier.in_focus(job(location="London, UK; Amsterdam, Netherlands; NYC; Singapore", state="NY"), c)[0]


def test_tier_ignores_fit():
    c = ctx()
    a, b = tier.tier(job(company="Jane Street", fit=95), c), tier.tier(job(company="Jane Street", fit=51), c)
    assert a == b and a["tier"] == 1


def test_company_and_opportunity_rank():
    c = ctx()
    elite = tier.tier(job(company="Jane Street"), c)
    unknown = tier.tier(job(company="Tiny Startup"), c)
    assert elite["tier"] == 1 and unknown["tier"] == 3 and elite["points"] > unknown["points"]
    paid = tier.tier(job(company="Tiny Startup", pay="$60 – $70 an hour", visa="sponsors",
                         description="Our summer internship program includes mentorship and return offers."), c)
    assert paid["points"] > unknown["points"] and "return offers" in paid["why"] and "says it sponsors" in paid["why"]
    meta = tier.tier(job(company="Meta"), c)
    assert meta["tier"] == 1 and "1500 H-1B approvals" in meta["why"]  # "meta" found its filing name "meta platforms"
    dream = tier.tier(job(company="Acme Analytics"), c)
    assert dream["parts"]["dream"] == c["rules"]["dream_bonus"] and dream["why"][0] == "a dream company"


def test_pay_bands():
    assert round(tier._pay_hourly("$120,000 – $150,000 a year")) == 65
    assert tier._pay_hourly("$45 – $55 an hour") == 50
    assert tier._pay_hourly("") is None
