"""Resume fit (jobfinder/fit.py) against the standard in skills/job-triage/references/resume-fit.md. Uses a made-up candidate."""
import re

from jobfinder import fit

CAND = {
    "level": "masters", "graduation": "2028-05", "gpa": 3.4, "months": 10, "fields": {"data science": 1.0, "economics": 1.0},
    "domains": ["finance", "consulting", "tech"], "languages": ["mandarin"], "licenses": [],
    "strength": {s: 1.0 for s in ("python", "sql", "statistics", "ml", "pandas", "excel", "markets", "portfolio", "investresearch",
                                  "clientservice", "finmodel", "valuation", "regression", "timeseries", "dataviz", "r")},
}


def job(title, description="", **kw):
    return {"title": title, "company": kw.pop("company", "Acme"), "description": description, "level": kw.pop("level", "internship"),
            "industry": kw.pop("industry", "other"), "role_type": kw.pop("role_type", None), "years": kw.pop("years", None), **kw}


DS = """About the role
You will build models with our data science team.
Qualifications
Currently pursuing a Bachelor's, Master's or PhD in Statistics, Computer Science, Economics or a related field
Experience with Python and SQL
Knowledge of machine learning and statistics
Preferred Qualifications
Experience with Spark is a plus
Benefits
Free lunch and Python books"""


def test_sections_any_of_and_preferred():
    r = fit.requirements(job("Data Science Intern", DS + "\nQualifications\nProficiency in Tableau, Power BI, or Looker"))
    assert ["python"] in r["req"] and ["sql"] in r["req"] and ["spark"] in r["pref"]
    assert ["tableau", "powerbi", "looker"] in r["req"]  # one any-of group
    assert r["basis"] == "requirements" and {"bachelors", "masters", "phd"} <= set(r["levels"])
    assert {"statistics", "computer science", "economics"} <= set(r["fields"]) and r["related_field"]


def test_strong_data_job_scores_a_or_b():
    d = fit.score(job("Data Science Intern", DS, role_type="data-science"), CAND)
    assert d["fit"] >= 65 and d["grade"] in "AB" and "Python" in d["matched"]
    assert d["track"] == "data-science" and not d["gaps"]


def test_wealth_track_and_any_field():
    d = fit.score(job("Private Wealth Management Summer Intern", "Requirements\nInterest in financial markets and portfolio management\n"
                      "Strong Excel skills\nClient service mindset", industry="finance"), CAND)
    assert d["track"] == "wealth" and d["grade"] in "AB"


def test_phd_only_caps_and_ms_phd_does_not():
    assert fit.score(job("PhD Quantitative Research Intern", DS), CAND)["fit"] <= 35
    assert "asks for a PhD" not in fit.score(job("2027 Summer Intern, MS/PhD, Machine Learning", DS), CAND)["gaps"]


def test_eligibility_caps():
    under = fit.score(job("Analyst Intern", "Requirements\nRising seniors pursuing a bachelor's degree\nExcel skills"), CAND)
    assert under["fit"] <= 60 and "asks for undergraduates" in under["gaps"]
    gpa = fit.score(job("Analyst Intern", "Requirements\nMinimum GPA of 3.7 required\nPython and SQL"), CAND)
    assert gpa["fit"] <= 60 and any(g.startswith("GPA") for g in gpa["gaps"])
    grad = fit.score(job("Analyst Intern", "Requirements\nGraduating between December 2026 and June 2027\nPython"), CAND)
    assert grad["fit"] <= 55
    assert fit.score(job("Senior Data Scientist", DS, level="senior"), CAND)["fit"] <= 30
    assert fit.score(job("Data Analyst", DS, level="entry", years=5), CAND)["fit"] <= 30
    lang = fit.score(job("Analyst Intern", "Requirements\nFluent in Spanish required\nExcel"), CAND)
    assert lang["fit"] <= 60
    zh = fit.score(job("Analyst Intern", "Requirements\nFluency in Mandarin required\nExcel and SQL"), CAND)
    assert "Mandarin" in zh["matched"] and zh["parts"]["bonus"] == 4


def test_licenses_held_vs_on_the_job():
    held = fit.score(job("Wealth Associate", "Requirements\nMust hold the Series 7 license currently\nExcel", level="entry"), CAND)
    assert held["fit"] <= 60
    later = fit.score(job("Wealth Intern", "Requirements\nExcel\nYou will obtain the SIE within 90 days of hire"), CAND)
    assert any("SIE" in n for n in later["notes"]) and not any("SIE" in g for g in later["gaps"])


def test_title_only_is_capped_and_weak_fields_stay_low():
    t = fit.score(job("Data Science Intern", "", role_type="data-science"), CAND)
    assert t["basis"] == "title" and t["fit"] <= 70
    legal = fit.score(job("Legal Intern", "Requirements\nLaw school students with legal research and litigation experience\nExcel"), CAND)
    assert legal["fit"] < 50


def test_fields_listed_after_a_colon():
    r = fit.requirements(job("Trading Intern", "Requirements\nCurrently pursuing a degree in:\nMathematics\nStatistics\nEconomics\n\nAbout us\nWe trade."))
    assert {"mathematics", "statistics", "economics"} <= set(r["fields"])


def test_curly_apostrophes():
    r = fit.requirements(job("Trading Intern", "Requirements\nCurrently pursuing a Bachelor’s, Master’s, or PhD\nPython"))
    assert {"bachelors", "masters", "phd"} <= set(r["levels"])


def test_quick_skill_scan_finds_what_the_full_patterns_find():
    text = ("Python, R, SQL (PostgreSQL), SAS, Stata, MATLAB, Excel pivot tables, VBA, Java, C++, C#, TypeScript, Scala, kdb+, pandas, NumPy, "
            "scikit-learn, PyTorch, Keras, XGBoost, PySpark, Hive, Airflow, dbt, Kafka, Snowflake, AWS, Docker, GitHub, Linux, Tableau, Power BI, "
            "Looker, dashboards, ETL pipelines, data modeling, REST APIs, LaTeX, statistical inference, probability, regression, A/B testing, "
            "causal inference, econometrics, time-series forecasting, machine learning, k-means clustering, deep learning, NLP, LLMs, computer vision, "
            "feature engineering, optimization, linear algebra, Bayesian, Monte Carlo, data cleaning, algorithms, financial modeling, DCF, GAAP, "
            "capital markets, asset allocation, due diligence, credit risk, derivatives, fixed income, market making, FactSet, financial planning, "
            "client-facing, Salesforce, real estate, PowerPoint, market research, project management, KPIs, SEO, sales, supply chain, audit, tax, "
            "litigation, SolidWorks, PCR")
    fast = {s for s, _ in fit.skills_in(text)}
    full = {sid for sid, (_, rx) in fit.SKILLS.items() if re.search(rx, text, re.I)}
    assert fast == full and len(full) >= len(fit.SKILLS) - 2
