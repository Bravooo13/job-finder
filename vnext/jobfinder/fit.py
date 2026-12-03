"""Resume fit: how well a posting's qualifications match the owner's resume, 0-100, for any kind of role
(data, quant, wealth management, banking, consulting...). The standard is
skills/job-triage/references/resume-fit.md; keep the two in step (bump VERSION when the rules change).

- build(): the owner's evidence (skills, degree, fields, graduation, GPA, months of work, domains, languages)
  from private/files/resume.txt and profile.yaml -> private/fit.yaml (his edits under `extra` / `ignore` stay)
- requirements(job): what the posting asks, split into required and preferred
- score(job, cand): {"fit", "grade", "label", "track", "parts", "matched", "partial", "missing", "gaps", "notes", "basis"}
"""
from __future__ import annotations

import bisect
import datetime
import hashlib
import json
import re
from typing import Any, Optional

import yaml

from . import classify, config

VERSION = 5
FIT_FILE = config.PRIVATE / "fit.yaml"
RESUME_TEXT = config.FILES / "resume.txt"

# ------------------------------------------------------------------ skills: id -> (label, pattern)
# Patterns run case-insensitively; (?-i:...) marks short names that only count in their usual capitals (R, SAS, Excel).
SKILLS: dict[str, tuple[str, str]] = {
    "python": ("Python", r"\bpython\b"),
    "r": ("R", r"(?-i:\bR\b)(?![&/'’-])|\brstudio\b|\btidyverse\b"),
    "sql": ("SQL", r"\b(?:sql|mysql|postgres(?:ql)?|t-sql|pl/sql|sqlite|nosql)\b"),
    "sas": ("SAS", r"(?-i:\bSAS\b)"),
    "stata": ("Stata", r"\bstata\b"),
    "matlab": ("MATLAB", r"\bmatlab\b"),
    "excel": ("Excel", r"(?-i:\bExcel\b)|\bspreadsheets?\b|\bvlookups?\b|\bpivot ?tables?\b|\bms office\b|\bmicrosoft office\b"),
    "vba": ("VBA", r"\bvba\b|\bexcel macros\b"),
    "java": ("Java", r"\bjava\b(?!\s*script)"),
    "cpp": ("C++", r"c\+\+|\bcpp\b"),
    "csharp": ("C#", r"(?<!\w)c#"),
    "javascript": ("JavaScript", r"\b(?:javascript|typescript|node\.?js|react)\b"),
    "scala": ("Scala", r"\bscala\b"),
    "kdb": ("kdb+/q", r"\bkdb\b"),
    "pandas": ("pandas", r"\bpandas\b|\bpolars\b"),
    "numpy": ("NumPy/SciPy", r"\bnumpy\b|\bscipy\b"),
    "sklearn": ("scikit-learn", r"scikit[- ]learn|\bsklearn\b"),
    "pytorch": ("PyTorch", r"\bpytorch\b"),
    "tensorflow": ("TensorFlow/Keras", r"\btensorflow\b|\bkeras\b"),
    "xgboost": ("gradient boosting", r"\b(?:xgboost|lightgbm|catboost|gradient[- ]boost\w*)\b"),
    "spark": ("Spark", r"\b(?:apache spark|pyspark|spark sql|spark)\b"),
    "hadoop": ("Hadoop/Hive", r"\b(?:hadoop|hive|mapreduce)\b"),
    "airflow": ("Airflow", r"\b(?:airflow|dagster|prefect)\b"),
    "dbt": ("dbt", r"\bdbt\b"),
    "kafka": ("Kafka", r"\bkafka\b"),
    "warehouse": ("data warehouses", r"\b(?:snowflake|bigquery|redshift|databricks|data warehous\w+|lakehouse)\b"),
    "cloud": ("cloud (AWS/GCP/Azure)", r"\b(?:aws|amazon web services|gcp|google cloud|azure|sagemaker)\b"),
    "docker": ("Docker/Kubernetes", r"\b(?:docker|kubernetes)\b"),
    "git": ("Git", r"\b(?:git|github|gitlab|version control)\b"),
    "linux": ("Linux/shell", r"\b(?:linux|unix|bash|shell scripting)\b"),
    "tableau": ("Tableau", r"\btableau\b"),
    "powerbi": ("Power BI", r"\bpower ?bi\b"),
    "looker": ("Looker/other BI", r"\b(?:looker|qlik|superset|metabase)\b"),
    "dataviz": ("data visualization", r"\b(?:data visuali[sz]ation|visuali[sz]ations?|dashboards?|matplotlib|seaborn|plotly|ggplot2?)\b"),
    "etl": ("ETL/data pipelines", r"\b(?:etl|elt|data pipelines?|data ingestion)\b"),
    "datamodeling": ("data modeling", r"\b(?:data model(?:l)?ing|schema design|dimensional model\w*)\b"),
    "api": ("APIs", r"\b(?:rest(?:ful)? apis?|apis?)\b"),
    "latex": ("LaTeX", r"\blatex\b"),
    "statistics": ("statistics", r"\bstatistic(?:s|al)\b"),
    "probability": ("probability", r"\bprobabilit(?:y|ies|istic)\b|\bstochastic\b"),
    "regression": ("regression", r"\bregressions?\b|\blinear models?\b|\bglms?\b"),
    "hypothesis": ("hypothesis testing", r"\bhypothesis test\w*|\bsignificance test\w*|\bt-tests?\b|\banova\b|\bstatistical inference\b"),
    "abtest": ("A/B testing & experiments", r"\ba/b test\w*|\bab test\w*|\bexperimentation\b|\bexperimental design\b|\brandomi[sz]ed (?:controlled )?trials?\b"),
    "causal": ("causal inference", r"\bcausal (?:inference|analysis|model\w*)\b|\bdifference[- ]in[- ]differences?\b|\binstrumental variables?\b|\bpropensity scor\w+"),
    "econometrics": ("econometrics", r"\beconometric\w*"),
    "timeseries": ("time series & forecasting", r"\btime[- ]series\b|\barima\b|\bgarch\b|\bforecast(?:ing|s)?\b"),
    "ml": ("machine learning", r"\bmachine learning\b|\bml models?\b|\bpredictive model\w*|\bsupervised\b|\bunsupervised\b|\brandom forests?\b|\bsvms?\b|\bsupport vector\b|\bknn\b|\bnaive bayes\b|\bclassification models?\b"),
    "clustering": ("clustering & segmentation", r"\bclustering\b|\bk-means\b|\bcustomer segmentation\b"),
    "deeplearning": ("deep learning", r"\bdeep learning\b|\bneural net\w*|\blstms?\b|\btransformers?\b|\bcnns?\b|\brnns?\b"),
    "nlp": ("NLP", r"\bnlp\b|\bnatural language processing\b|\btext mining\b|\btext analytics\b"),
    "llm": ("LLMs & generative AI", r"\bllms?\b|\blarge language models?\b|\bgenerative ai\b|\bgen ?ai\b|\bprompt engineering\b|\bretrieval[- ]augmented\b"),
    "cv": ("computer vision", r"\bcomputer vision\b|\bimage (?:recognition|processing|classification)\b"),
    "featureeng": ("feature engineering", r"\bfeature (?:engineering|selection|extraction)\b|\bengineered (?:predictive )?features\b"),
    "optimization": ("optimization", r"\boptimization\b|\blinear programming\b|\boperations research\b|\bconvex\b"),
    "linalg": ("linear algebra & calculus", r"\blinear algebra\b|\bcalculus\b"),
    "bayesian": ("Bayesian methods", r"\bbayesian\b"),
    "montecarlo": ("simulation", r"\bmonte carlo\b|\bsimulations?\b"),
    "datacleaning": ("data cleaning", r"\bdata (?:cleaning|wrangling|preparation|quality|munging)\b|\bclean(?:ed|ing)? (?:and \w+ )?(?:\w+ )?data(?:sets?)?\b"),
    "algorithms": ("algorithms & data structures", r"\balgorithms\b|\bdata structures\b"),
    "finmodel": ("financial modeling", r"\bfinancial model(?:l)?ing\b|\bfinancial models?\b|\bthree[- ]statement\b|\b3-statement\b|\blbos?\b|\bcash flow (?:models?|projections?)\b"),
    "valuation": ("valuation (DCF, comps)", r"\bvaluations?\b|\bdcf\b|\bdiscounted cash flow\b|\bcomparable compan\w+|\bprecedent transactions\b"),
    "accounting": ("accounting & financial statements", r"\baccounting\b|\bfinancial statements?\b|\bbalance sheets?\b|\bincome statements?\b|\bgaap\b"),
    "markets": ("financial markets", r"\bfinancial markets?\b|\bcapital markets?\b|\bequit(?:y|ies) markets?\b|\bstock market\b|\bmacroeconomic\w*|\bmarket (?:trends|positioning|conditions)\b|\bsecurities\b"),
    "portfolio": ("portfolio management", r"\bportfolio (?:management|construction|analysis|analytics|monitoring)\b|\basset allocation\b|\brebalanc\w+|\bperformance attribution\b"),
    "investresearch": ("investment research & due diligence", r"\binvestment (?:research|analysis|memos?)\b|\bequity research\b|\bdue diligence\b|\bindustry research\b|\binvestor reports?\b"),
    "risk": ("risk analysis", r"\brisk (?:management|analy\w+|control|exposure|models?)\b|\bcredit risk\b|\bmarket risk\b|\bstress test\w*|\bvalue at risk\b"),
    "derivatives": ("derivatives & options", r"\bderivatives\b|\boptions (?:pricing|trading|theory)\b|\bfutures\b|\bswaps\b|\bblack[- ]scholes\b|\bgreeks\b"),
    "fixedincome": ("fixed income & rates", r"\bfixed income\b|\bbonds?\b|\byield curves?\b|\binterest rates?\b"),
    "trading": ("trading", r"\btrading\b|\bmarket[- ]making\b|\border execution\b|\btrading orders\b"),
    "fintools": ("Bloomberg/FactSet/Capital IQ", r"\bbloomberg terminal\b|\bfactset\b|\bcapital iq\b|\bcapiq\b|\brefinitiv\b|\bpitchbook\b|(?-i:\bBloomberg\b)(?= (?:terminal|data|or))|(?-i:\bWind\b)(?= (?:datasets?|data|terminal))"),
    "financialplanning": ("financial planning", r"\bfinancial planning\b|\bretirement planning\b|\bestate planning\b|\bwealth planning\b|\btax planning\b"),
    "clientservice": ("client service", r"\bclient service\b|\bclient relationships?\b|\bclient[- ]facing\b|\brelationship management\b|\bclient meetings?\b|\binstitutional investors\b"),
    "crm": ("CRM (Salesforce)", r"\bsalesforce\b|\bcrm\b"),
    "realestate": ("real estate analysis", r"\breal estate\b|\bcap rates?\b|\breits?\b|\bnoi\b"),
    "powerpoint": ("PowerPoint & presentations", r"\bpowerpoint\b|\bslide decks?\b|\bpresentations?\b|\bpresenting\b"),
    "marketresearch": ("market & industry research", r"\bmarket research\b|\bcompetitive analysis\b|\bmarket sizing\b|\bindustry analysis\b|\bsector analysis\b|\bfeasibility (?:studies|reports?)\b"),
    "projectmgmt": ("project management", r"\bproject manag\w+|\bstakeholder management\b|\bproject manager\b"),
    "marketing": ("marketing", r"\bdigital marketing\b|\bseo\b|\bsocial media\b|\bmarketing campaigns?\b|\bgoogle analytics\b|\bbranding\b|\bcontent creation\b|\bcopywriting\b"),
    "sales": ("sales", r"\bsales\b|\blead generation\b|\bprospecting\b|\bcold call\w*|\bbusiness development\b"),
    "supplychain": ("supply chain & logistics", r"\bsupply chain\b|\blogistics\b|\binventory\b|\bprocurement\b|\bstrategic sourcing\b|\berp\b|(?-i:\bSAP\b)"),
    "audit": ("audit & controls", r"\baudit(?:s|ing|or)?\b|\binternal controls?\b|\bsox\b"),
    "tax": ("tax", r"\btax(?:es|ation)?\b(?! planning)"),
    "legal": ("legal research", r"\blegal research\b|\blaw school\b|\blitigation\b|\bparalegal\b|\bcase law\b|\bwestlaw\b"),
    "engdesign": ("engineering design (CAD, circuits)", r"\bcad\b|\bsolidworks\b|\bautocad\b|\bcircuits?\b|\bpcbs?\b|\bembedded\b|\bfirmware\b|\bverilog\b|\bvhdl\b|\bfpga\b|\bmechanical design\b|\bfinite element\b"),
    "labscience": ("lab science", r"\bwet lab\b|\blab(?:oratory)? (?:techniques|experience|skills)\b|\bmolecular biology\b|\bcell culture\b|\bpcr\b|\bproteins?\b|\bassays?\b"),
    "design": ("design & UX research", r"\bfigma\b|\bux\b|\bui/ux\b|\buser research\b|\bwireframe\w*|\busability\b|\binteraction design\b|\bvisual design\b|\badobe (?:xd|illustrator|photoshop)\b"),
    "reporting": ("reporting & KPIs", r"\breporting\b|\bkpis?\b|\bperformance reports?\b|\bweekly reports?\b"),
}
# Partial credit: a skill counts half when the resume shows one of these instead.
RELATED: dict[str, list[str]] = {
    "pytorch": ["tensorflow", "deeplearning"], "tensorflow": ["pytorch", "deeplearning"], "deeplearning": ["ml"],
    "xgboost": ["ml", "sklearn"], "sklearn": ["ml"], "ml": ["sklearn", "statistics"], "spark": ["sql", "pandas", "hadoop"], "hadoop": ["spark"],
    "warehouse": ["sql"], "dbt": ["sql"], "etl": ["sql", "pandas"], "airflow": ["etl"], "kdb": ["sql"], "datamodeling": ["sql"],
    "sas": ["r", "stata", "python"], "stata": ["r", "sas"], "matlab": ["python", "r"], "scala": ["java", "python"], "java": ["cpp"],
    "cpp": ["java"], "csharp": ["java", "cpp"], "numpy": ["pandas", "python"], "pandas": ["python"], "vba": ["excel"],
    "tableau": ["powerbi", "looker", "dataviz"], "powerbi": ["tableau", "looker", "dataviz"], "looker": ["tableau", "powerbi"], "dataviz": ["tableau", "powerbi"],
    "abtest": ["hypothesis", "statistics"], "causal": ["econometrics", "regression"], "econometrics": ["regression", "statistics"],
    "hypothesis": ["statistics"], "probability": ["statistics"], "bayesian": ["statistics"], "timeseries": ["econometrics", "regression"],
    "regression": ["statistics"], "nlp": ["ml"], "llm": ["nlp", "deeplearning"], "cv": ["deeplearning"], "clustering": ["ml"], "featureeng": ["ml"],
    "montecarlo": ["probability", "statistics"], "optimization": ["linalg"], "finmodel": ["valuation", "excel"], "valuation": ["finmodel"],
    "portfolio": ["investresearch", "markets"], "investresearch": ["markets"], "risk": ["statistics", "finmodel"], "derivatives": ["markets", "probability"],
    "fixedincome": ["markets"], "trading": ["markets", "portfolio"], "financialplanning": ["portfolio", "markets"], "clientservice": ["investresearch"],
    "crm": ["clientservice"], "marketresearch": ["investresearch"], "fintools": ["markets"],
}

# ------------------------------------------------------------------ tracks: what a role of each kind needs when the posting says little
TRACKS: dict[str, tuple[str, list[str]]] = {
    "data-science": ("Data science & ML", ["python", "sql", "statistics", "ml", "pandas"]),
    "analytics": ("Data & business analytics", ["sql", "excel", "dataviz", "python", "statistics"]),
    "data-engineering": ("Data engineering", ["python", "sql", "etl", "spark", "cloud"]),
    "quant": ("Quant research & trading", ["python", "probability", "statistics", "timeseries", "ml", "cpp"]),
    "wealth": ("Wealth & asset management", ["markets", "portfolio", "excel", "investresearch", "clientservice"]),
    "finance": ("Banking & investing", ["excel", "finmodel", "valuation", "accounting", "markets"]),
    "consulting": ("Consulting & strategy", ["excel", "powerpoint", "marketresearch", "finmodel", "dataviz"]),
    "economics": ("Economics & research", ["econometrics", "statistics", "stata", "r", "python"]),
    "risk": ("Risk & compliance", ["risk", "excel", "sql", "statistics"]),
    "software": ("Software engineering", ["java", "javascript", "algorithms", "git", "python"]),
    "hardware": ("Hardware & engineering", ["engdesign", "matlab", "cpp"]),
    "product": ("Product", ["sql", "abtest", "dataviz", "projectmgmt"]),
    "design": ("Design & UX research", ["design"]),
    "accounting": ("Accounting", ["accounting", "audit", "tax", "excel"]),
    "operations": ("Operations", ["supplychain", "excel", "projectmgmt", "sql"]),
    "marketing": ("Marketing & sales", ["marketing", "sales", "marketresearch", "dataviz"]),
    "other": ("Other", []),
}


INDUSTRY_TRACK = {"consulting": "consulting", "quant": "quant", "finance": "finance", "insurance": "risk", "fintech": "analytics"}


def track(job: dict, skills: Optional[list[str]] = None) -> str:
    """The kind of role: from the title, else from the skills the posting asks for, else from the employer's industry."""
    tr = _title_track(job)
    if tr != "other":
        return tr
    if skills:
        best = max((t for t in TRACKS if t != "other"), key=lambda t: len(set(TRACKS[t][1]) & set(skills)))
        if len(set(TRACKS[best][1]) & set(skills)) >= 2:
            return best
    return INDUSTRY_TRACK.get(job.get("industry") or "", "other")


def _title_track(job: dict) -> str:
    t = job.get("title") or ""
    if re.search(r"\bdata engineer|\banalytics engineer|\betl\b", t, re.I):
        return "data-engineering"
    if re.search(r"\bwealth|private bank|private client|financial advis|asset management|investment management|portfolio (?:management|analyst)", t, re.I):
        return "wealth"
    if re.search(r"\b(?:product|ux|ui|visual|graphic|interaction|brand|web) design|\bdesigner\b|\bux\b|\buser research", t, re.I):
        return "design"
    rt = job.get("role_type") or classify.role_type(t)
    return rt if rt in TRACKS else "other"


# ------------------------------------------------------------------ fields of study
FIELDS: dict[str, str] = {
    "data science": r"data scien\w*|\banalytics\b|applied data",
    "statistics": r"statistic\w*|biostatistic\w*",
    "mathematics": r"\bmath\w*",
    "computer science": r"computer science|computational|computer engineering|\bcs\b",
    "economics": r"econom\w+",
    "finance": r"\bfinanc\w*",
    "business": r"\bbusiness\b|\bcommerce\b|\bmanagement\b",
    "accounting": r"\baccounting\b",
    "engineering": r"\bengineering\b",
    "physics": r"\bphysics\b",
    "operations research": r"operations research|industrial engineering",
    "quantitative": r"\bquantitative (?:field|discipline|subject|major|degree|area|program)s?\b|\bstem\b|\btechnical (?:field|discipline|degree)s?\b",
}
# How much a candidate's field (key of the inner dict) counts for the field a posting asks for.
NEAR: dict[str, dict[str, float]] = {
    "statistics": {"data science": .8, "mathematics": .7, "economics": .5},
    "mathematics": {"statistics": .7, "physics": .7, "data science": .5, "computer science": .5, "economics": .4},
    "computer science": {"data science": .7, "engineering": .5, "mathematics": .4},
    "data science": {"statistics": .8, "computer science": .7, "mathematics": .6, "economics": .4},
    "economics": {"finance": .6, "business": .5, "statistics": .4},
    "finance": {"economics": .8, "business": .7, "accounting": .6},
    "business": {"economics": .8, "finance": .8, "accounting": .7},
    "accounting": {"finance": .5, "business": .5, "economics": .3},
    "engineering": {"computer science": .6, "physics": .6},
    "physics": {"mathematics": .6, "engineering": .5},
    "operations research": {"mathematics": .7, "statistics": .7, "data science": .6, "engineering": .6, "economics": .4},
    "quantitative": {"data science": 1, "statistics": 1, "mathematics": 1, "computer science": 1, "physics": 1, "engineering": 1,
                     "operations research": 1, "economics": .8, "finance": .6},
}
QUANT_FIELDS = set(NEAR["quantitative"])

LANGS = {"mandarin": r"mandarin|chinese", "cantonese": r"cantonese", "spanish": r"spanish", "french": r"french", "german": r"german",
         "japanese": r"japanese", "korean": r"korean", "portuguese": r"portuguese", "italian": r"italian", "hindi": r"hindi",
         "arabic": r"arabic", "russian": r"russian", "vietnamese": r"vietnamese"}
LICENSES = {"SIE": r"(?-i:\bSIE\b)", "Series 7": r"\bseries 7\b", "Series 63": r"\bseries 63\b", "Series 65": r"\bseries 65\b",
            "Series 66": r"\bseries 66\b", "CFA": r"(?-i:\bCFA\b)", "CFP": r"(?-i:\bCFP\b)", "CPA": r"(?-i:\bCPA\b)", "FRM": r"(?-i:\bFRM\b)"}
DOMAINS = {
    "finance": r"securit|portfolio|\bfunds?\b|invest|financ|leasing|\bbank|valuation|\bdcf\b|cash flow|trading|asset",
    "consulting": r"consult",
    "healthcare": r"health|medical|clinical|hospital|patient",
    "realestate": r"real estate|propert|cap rate",
    "media": r"esports|gaming|\bgames?\b|entertainment",
    "tech": r"machine learning|software|intelligent technology|\bai\b|big data",
    "energy": r"energy storage|solar|\benergy\b",
    "government": r"government|public policy",
}
NEAR_DOMAIN = {"quant": {"finance"}, "fintech": {"finance", "tech"}, "insurance": {"finance"}, "finance": {"quant", "fintech"},
               "consulting": {"finance"}, "hardware": {"tech"}, "education": {"government"}}

GRADES = [(80, "A", "Strong fit"), (65, "B", "Good fit"), (50, "C", "Stretch"), (0, "D", "Weak fit")]

try:
    from re import _parser as _sre
except ImportError:  # Python 3.10
    import sre_parse as _sre  # type: ignore


def _starts(items) -> tuple[list[str], bool]:
    """The literal text each match of a parsed pattern must start with (lowercase), and whether it covers the whole pattern."""
    outs, c = [""], _sre
    for op, av in items:
        if op in (c.AT, c.ASSERT, c.ASSERT_NOT):
            continue
        if op == c.LITERAL:
            outs = [o + chr(av).lower() for o in outs]
            continue
        if op in (c.SUBPATTERN, c.BRANCH):
            subs = [_starts(av[-1])] if op == c.SUBPATTERN else [_starts(b) for b in av[1]]
            outs = [o + s for o in outs for sub, _ in subs for s in sub]
            if all(done for _, done in subs):
                continue
        return outs, False
    return outs, True


def _hints(rx: str) -> Optional[list[str]]:
    starts, _ = _starts(_sre.parse(rx, re.I))
    return None if any(len(x) < 3 for x in starts) else sorted(set(starts))


_SKILL_RX = {sid: (re.compile(rx, re.I), _hints(rx)) for sid, (_, rx) in SKILLS.items()}


def skills_in(text: str) -> list[tuple[str, int]]:
    """(skill id, position) for every skill named in the text. Each pattern runs only when its first letters appear."""
    low, out = (text or "").lower(), []
    for sid, (rx, hints) in _SKILL_RX.items():
        if hints is None or any(h in low for h in hints):
            out += [(sid, m.start()) for m in rx.finditer(text)]
    return sorted(out, key=lambda x: x[1])


# ------------------------------------------------------------------ the candidate

def build(write: bool = True) -> dict:
    """The owner's evidence from resume.txt (skills section = listed; experience, projects, thesis = used) and profile.yaml."""
    prof = config.profile()
    text = RESUME_TEXT.read_text(encoding="utf-8") if RESUME_TEXT.exists() else ""
    skills: dict[str, str] = {}
    kind = "used"
    for line in text.splitlines():
        h = line.strip().lower()
        if re.fullmatch(r"(technical )?skills( & \w+)?|technical|tools|skills and interests", h):
            kind = "listed"
            continue
        if re.fullmatch(r"education|experience|work experience|professional experience|projects?|research( experience)?|senior thesis|thesis|"
                        r"leadership|community|activities|awards|publications|certifications?", h):
            kind = "listed" if h == "education" else "used"
            continue
        if re.match(r"\s*(technical|skills|tools|software|programming)\s*:", line, re.I):  # "Technical: Python, SQL" under any heading
            for sid, _ in skills_in(line):
                skills.setdefault(sid, "listed")
            continue
        for sid, _ in skills_in(line):
            if kind == "used" or sid not in skills:
                skills[sid] = kind
    exp = prof.get("experience") or []
    for e in exp:
        for sid, _ in skills_in(f"{e.get('title', '')}. {e.get('description', '')}"):
            skills[sid] = "used"
    months = 0
    domains: list[str] = []
    for e in exp:
        try:
            s, f = (datetime.date.fromisoformat(f"{e[k]}-01") for k in ("start", "end"))
            months += max(1, (f.year - s.year) * 12 + f.month - s.month + 1)
        except (KeyError, ValueError, TypeError):
            pass
        blob = f"{e.get('company', '')} {e.get('title', '')} {e.get('description', '')}"
        domains += [d for d, rx in DOMAINS.items() if re.search(rx, blob, re.I) and d not in domains]
    fields: dict[str, float] = {}

    def add_fields(s: str, weight: float) -> None:
        for f, rx in FIELDS.items():
            if f != "quantitative" and re.search(rx, s or "", re.I):
                fields[f] = max(fields.get(f, 0), weight)

    add_fields(prof.get("major", ""), 1.0)
    add_fields(prof.get("previousMajor", ""), 1.0)
    prev = prof.get("previousDegree") or ""
    main, _, minors = prev.partition("Minor")
    add_fields(main, 1.0)
    add_fields(minors, 0.5)
    deg = f"{prof.get('degree', '')}".lower()
    level = "phd" if re.search(r"ph\.?d|doctor", deg) else "mba" if "mba" in deg else "masters" if re.search(r"\bm\.?s\b|master|\bm\.?a\b|msc", deg) else "bachelors"
    langs = [l for l, rx in LANGS.items() if re.search(rx, f"{prof.get('languages', '')} {text}", re.I)]
    try:
        gpa = float(prof.get("gpa") or 0) or None
    except ValueError:
        gpa = None
    old = load_file()
    cand = {"level": level, "graduation": str(prof.get("graduation") or ""), "gpa": gpa, "fields": fields, "months": months,
            "domains": domains, "languages": langs, "licenses": old.get("licenses") or [],
            "skills": dict(sorted(skills.items())), "extra": old.get("extra") or {}, "ignore": old.get("ignore") or []}
    if write:
        FIT_FILE.write_text("# Your evidence for the resume-fit score (skills/job-triage/references/resume-fit.md).\n"
                            "# `python -m jobfinder fit --build` rewrites it from files/resume.txt and profile.yaml; it keeps\n"
                            "# `licenses`, `extra` (skills to add: used | listed) and `ignore` (skills not to count), which are yours.\n"
                            + yaml.safe_dump(cand, sort_keys=False, allow_unicode=True))
    return cand


def load_file() -> dict:
    try:
        return yaml.safe_load(FIT_FILE.read_text()) or {}
    except (OSError, yaml.YAMLError):
        return {}


def candidate() -> dict:
    c = load_file() or build()
    skills = {**(c.get("skills") or {}), **(c.get("extra") or {})}
    for s in c.get("ignore") or []:
        skills.pop(s, None)
    return {**c, "strength": {s: 1.0 if v == "used" else 0.8 for s, v in skills.items() if s in SKILLS}}


def key(cand: Optional[dict] = None) -> str:
    """Changes when the rules or the owner's evidence change: stored fits with another key are recomputed."""
    c = cand or candidate()
    return f"{VERSION}-" + hashlib.sha1(json.dumps(c, sort_keys=True, default=str).encode()).hexdigest()[:10]


# ------------------------------------------------------------------ the posting

H_OTHER = re.compile(r"benefit|perks|compensation|salary|pay (range|transparency)|about (us|the (company|team|firm))|who we are|what we offer|"
                     r"equal (employment|opportunity)|\beeo\b|our (culture|values|mission)|why (join|work)|how to apply|accommodation|privacy", re.I)
H_PREF = re.compile(r"preferred|nice[- ]to[- ]have|bonus|pluses|desired|ideally|additional (qualifications|skills)|stand out|extra credit|plus", re.I)
H_REQ = re.compile(r"qualifications?|requirements?|what you('ll)? (need|bring|have)|who you are|you (have|bring|are|might be)|looking for|about you|"
                   r"your (background|profile|experience|skills)|you('ll)? need|ideal candidate|to be successful|must[- ]haves?|is this you|"
                   r"skills|experience|education|eligibility", re.I)
H_RESP = re.compile(r"responsibilit|what you('ll| will) (do|work on|be doing)|the role|your role|day[- ]to[- ]day|in this role|job description|"
                    r"what you'?ll|the opportunity|projects?|overview|summary", re.I)
PREF_LINE = re.compile(r"\b(preferred|a plus|is a plus|are a plus|nice to have|bonus|desirable|ideally|not required|helpful)\b", re.I)
REQ_LINE = re.compile(r"\b(experience (with|in|using)|proficien\w*|knowledge of|familiar\w*|skills? (in|with)|background in|understanding of|"
                      r"strong|must|required|requirement|degree|coursework|pursuing|enrolled|ability to|comfort\w* with|fluen\w*)\b", re.I)
ANY_OF = re.compile(r"\b(or|such as|e\.g\.?|eg|like|including|for example|one or more|at least one|any of)\b|/", re.I)
DEGREE_CTX = re.compile(r"degree|pursu|enrolled|student|candidate|currently|must|require|graduat|program|studying|major|ph\.?\s?d|master|bachelor|mba", re.I)
PHD = re.compile(r"\bph\.?\s?d\b|\bdoctoral\b|\bdoctorate\b", re.I)
MS = re.compile(r"master'?s|masters\b|\bm\.?s\.?(?=[\s,/)])|\bmsc\b|\bm\.?eng\b|graduate (student|degree|program|studies)|\bms/ph\.?d\b|advanced degree", re.I)
BS = re.compile(r"bachelor'?s|\bb\.?s\.?(?=[\s,/)])|\bb\.?a\.?(?=[\s,/)])|undergraduate|college degree|4-year degree|four-year degree|university degree", re.I)
MBA = re.compile(r"\bmba\b", re.I)
UNDERGRAD_ONLY = re.compile(r"rising (junior|senior|sophomore)s?|\b(sophomore|junior|senior) (year|standing|status)|undergraduate students?\b(?! or)|"
                            r"pursuing (a|an|your) (bachelor|undergraduate)(?!.{0,40}(master|graduate|ph\.?d))", re.I)
FIELD_CTX = re.compile(r"degree|major|field|discipline|background in|studying|coursework|program in|concentration|study of|student in", re.I)
RELATED_FIELD = re.compile(r"related (quantitative |technical |analytical )?(field|discipline|area|major)|or similar|or equivalent|similar field", re.I)
GRAD = re.compile(r"(graduat\w*|class of|grad(uation)? date|degree completion|completing (your|their|a) degree)[^.\n]{0,90}", re.I)
RETURNING = re.compile(r"return(ing)? to (school|your studies|campus|university)|at least one (semester|quarter|term) (remaining|left)|remaining after the internship", re.I)
GPA_RX = re.compile(r"(?:gpa|grade point average)[^.\n]{0,40}?([234]\.\d{1,2})|([234]\.\d{1,2})\s*(?:/\s*4\.0?\s*)?(?:\+|or (?:higher|above|better))?\s*(?:cumulative |minimum |overall )?(?:gpa|grade point)", re.I)
LANG_CTX = re.compile(r"fluen|proficien|native|bilingual|speak|spoken|written and verbal|language", re.I)
LIC_LATER = re.compile(r"obtain|within \d+|sponsor|pursue|willing|able to|ability to|after|upon|prior to start|plus|preferred|progress|eligible to sit|working toward|will (need|be required) to", re.I)


def _lines(text: str) -> list[tuple[str, str]]:
    """(kind, line) for each line: req | pref | resp | other | any (no headings in the posting)."""
    raw = [l.strip(" \t•·-*▪●◦–") for l in (text or "").splitlines()]
    raw = [l for l in raw if l]
    out, kind, headed = [], "any", False
    for l in raw:
        words = len(l.split())
        is_head = len(l) <= 80 and ((l.endswith(":") and words <= 12) or (words <= 5 and not re.search(r"[.;,]$", l))) and not skills_in(l)
        if is_head:
            h = None
            if H_OTHER.search(l):
                h = "other"
            elif H_PREF.search(l) and re.search(r"qualif|skill|experience|requirement|have|bring|points|plus|bonus|nice|preferred", l, re.I):
                h = "pref"
            elif H_REQ.search(l):
                h = "req"
            elif H_RESP.search(l):
                h = "resp"
            if h:
                kind, headed = h, True
                continue
        k = kind
        if k == "req" and PREF_LINE.search(l):
            k = "pref"
        elif k == "any":
            k = "pref" if PREF_LINE.search(l) else "req" if REQ_LINE.search(l) else "any"
        out.append((k, l))
    if not headed:  # no headings: requirement-looking lines count, the rest is context
        out = [("req" if k == "req" else "pref" if k == "pref" else "resp", l) for k, l in out]
    return out


def requirements(job: dict) -> dict:
    title, desc = ((job.get(k) or "").replace("’", "'").replace("‘", "'") for k in ("title", "description"))
    lines = _lines(desc)
    req_groups: list[list[str]] = []
    pref_groups: list[list[str]] = []
    mentioned: list[str] = []
    joined, starts, pos = "\n".join(l for _, l in lines), [], 0
    for _, l in lines:
        starts.append(pos)
        pos += len(l) + 1
    per_line: dict[int, list[str]] = {}
    for sid, at in skills_in(joined):
        per_line.setdefault(bisect.bisect_right(starts, at) - 1, []).append(sid)
    for i, (kind, l) in enumerate(lines):
        found = list(dict.fromkeys(per_line.get(i, [])))
        if not found:
            continue
        if kind in ("req", "pref"):
            groups = [found] if len(found) > 1 and ANY_OF.search(l) else [[s] for s in found]
            (req_groups if kind == "req" else pref_groups).extend(groups)
        else:
            mentioned += [s for s in found if s not in mentioned]
    # The same skill twice in one list counts once; a skill required elsewhere isn't also "preferred".
    seen: set = set()
    req_groups = [g for g in req_groups if not (frozenset(g) in seen or seen.add(frozenset(g)))]
    req_single = {g[0] for g in req_groups if len(g) == 1}
    pref_groups = [g for g in pref_groups if not (len(g) == 1 and g[0] in req_single) and not (frozenset(g) in seen or seen.add(frozenset(g)))]

    edu_text = "\n".join(l for k, l in lines if k in ("req", "pref", "any") and DEGREE_CTX.search(l))
    edu_all = f"{title}\n{edu_text}"
    levels = set()
    if PHD.search(edu_all):
        levels.add("phd")
    if MS.search(edu_all):
        levels.add("masters")
    if BS.search(edu_all):
        levels.add("bachelors")
    if MBA.search(edu_all):
        levels.add("mba")
    if re.search(r"\bph\.?\s?d\b", title, re.I) and not re.search(r"\bms\b|master|m\.s\.", title, re.I):
        levels = {"phd"}
    elif re.search(r"\bmba\b", title, re.I):
        levels = {"mba"}
    undergrad_only = bool(UNDERGRAD_ONLY.search(f"{title}\n{edu_text}")) and "masters" not in levels and "phd" not in levels
    fields, related, carry = set(), False, 0
    for k, l in lines:  # "...a degree in:" followed by a list of fields, one per line
        if k not in ("req", "pref", "any"):
            carry = 0
            continue
        ctx = FIELD_CTX.search(l)
        if ctx or (carry and len(l) <= 80):
            fields |= {f for f, rx in FIELDS.items() if re.search(rx, l, re.I)}
            related = related or bool(RELATED_FIELD.search(l))
        carry = 8 if ctx and l.endswith(":") else max(0, carry - 1) if not ctx else 0
    grad = sorted({int(y) for m in GRAD.finditer(desc) for y in re.findall(r"\b(20[2-3]\d)\b", m.group(0))})
    gpa = None
    for k, l in lines:
        for m in GPA_RX.finditer(l):
            v = float(m.group(1) or m.group(2))
            if 2.0 <= v <= 4.0 and re.search(r"minimum|at least|required|or (higher|above|better)|\+|must", l, re.I):
                gpa = (max(gpa[0], v) if gpa else v, k == "pref")
    langs = {}
    for k, l in lines:
        if LANG_CTX.search(l) and k in ("req", "pref"):
            for lang, rx in LANGS.items():
                if re.search(rf"\b(?:{rx})\b", l, re.I):
                    langs[lang] = langs.get(lang) or k
    lic = {}
    for name, rx in LICENSES.items():
        m = re.search(rx, desc, re.I)
        if m:
            ctx = desc[max(0, m.start() - 160): m.end() + 160]
            lic[name] = "later" if LIC_LATER.search(ctx) else "held"
    basis = "requirements" if req_groups else "description" if (mentioned or pref_groups) else "title"
    return {"req": req_groups, "pref": pref_groups, "mentioned": mentioned, "levels": sorted(levels), "undergrad_only": undergrad_only,
            "fields": sorted(fields), "related_field": related, "grad_years": grad, "returning": bool(RETURNING.search(desc)),
            "gpa": gpa, "languages": langs, "licenses": lic, "basis": basis}


# ------------------------------------------------------------------ the score

def _credit(sid: str, st: dict[str, float]) -> float:
    if sid in st:
        return st[sid]
    return max((0.5 * st[r] for r in RELATED.get(sid, []) if r in st), default=0.0)


def _coverage(groups: list[list[str]], st: dict[str, float]) -> tuple[float, list[str], list[str], list[str]]:
    matched, partial, missing, total = [], [], [], 0.0
    for g in groups:
        best = max(g, key=lambda s: _credit(s, st))
        c = _credit(best, st)
        total += c
        label = SKILLS[best][0] if c > 0 or len(g) == 1 else " or ".join(SKILLS[s][0] for s in g[:3])
        bucket = matched if c >= 0.75 else partial if c > 0 else missing
        if label not in matched + partial + missing:
            bucket.append(label)
    return (total / len(groups) if groups else 0.0), matched, partial, missing


PRIOR, PRIOR_WEIGHT = 0.4, 2  # a posting that names few skills we know says little: its coverage leans toward 40%
POINTS = {"skills": 45, "preferred": 10, "role": 25, "field": 10, "industry": 10}


def track_strength(tr: str, st: dict[str, float]) -> float:
    """How well the resume backs this kind of role: its coverage of the track's core skills (Other: 0.3, unknown work)."""
    core = TRACKS.get(tr, TRACKS["other"])[1]
    return sum(_credit(s, st) for s in core) / len(core) if core else 0.3


def score(job: dict, cand: dict, req: Optional[dict] = None) -> dict:
    """Match (0-100) = required skills 45 + preferred 10 + role 25 + field of study 10 + industry 10; then eligibility
    (level, degree, graduation, GPA, years, licenses, languages) caps or lowers it. See references/resume-fit.md."""
    r = req or requirements(job)
    st = cand.get("strength") or {}
    tr = track(job, [s for g in r["req"] + r["pref"] for s in g] + r["mentioned"])
    gaps, notes, caps, minus = [], [], [], 0
    basis = r["basis"]
    groups = r["req"]
    if not groups:  # no requirement list: the skills the posting names, topped up with the track's core
        core = [[s] for s in TRACKS[tr][1] if s not in r["mentioned"]]
        groups = [[s] for s in r["mentioned"][:8]] + core[: max(0, 5 - len(r["mentioned"]))]
    cov, matched, partial, missing = _coverage(groups, st)
    n = len(groups)
    adj = (cov * n + PRIOR * PRIOR_WEIGHT) / (n + PRIOR_WEIGHT) if n else PRIOR
    p_skills = POINTS["skills"] * adj
    x2: list[str] = []
    if r["pref"]:
        pcov, m2, p2, x2 = _coverage(r["pref"], st)
        matched += [m for m in m2 if m not in matched]
        partial += [m for m in p2 if m not in partial and m not in matched]
        p_pref = POINTS["preferred"] * pcov
    else:
        p_pref = POINTS["preferred"] * adj
    strength = track_strength(tr, st)
    p_role = POINTS["role"] * strength
    cf = cand.get("fields") or {}
    if r["fields"]:
        fc = max((w * (1.0 if c == f else NEAR.get(f, {}).get(c, 0)) for f in r["fields"] for c, w in cf.items()), default=0)
        if r["related_field"] and any(c in QUANT_FIELDS for c in cf):
            fc = max(fc, 0.6)
        p_field = POINTS["field"] * fc
        if fc < 0.5:
            gaps.append("field of study: asks for " + ", ".join(f for f in r["fields"] if f != "quantitative")[:70])
    else:
        p_field = POINTS["field"] * 0.7
    ind = job.get("industry") or "other"
    doms = set(cand.get("domains") or [])
    if ind in doms:
        p_ind = POINTS["industry"]
        notes.append(f"you've worked in {classify.INDUSTRIES.get(ind, ind).lower()}")
    else:
        p_ind = POINTS["industry"] * (0.7 if NEAR_DOMAIN.get(ind, set()) & doms else 0.6 if ind == "other" else 0.4)
    # Eligibility: caps (a hard "no") and deductions (a soft one).
    jl = job.get("level") or classify.level(job.get("title", ""), job.get("description", ""))
    if jl == "senior":
        gaps.append("senior role")
        caps.append(30)
    elif jl == "mid":
        minus += 10
        notes.append("level not stated: check it isn't experienced-only")
    lv, levels = cand.get("level", "bachelors"), set(r["levels"])
    if levels and not (lv in levels or (lv == "masters" and "bachelors" in levels) or (lv == "phd" and levels & {"masters", "phd"})):
        if levels == {"phd"}:
            gaps.append("asks for a PhD")
            caps.append(35)
        elif levels == {"mba"}:
            gaps.append("asks for an MBA")
            caps.append(45)
    if r["undergrad_only"] and lv != "bachelors":
        gaps.append("asks for undergraduates")
        caps.append(60)
    gy = int(str(cand.get("graduation") or "0")[:4] or 0)
    if r["grad_years"] and gy:
        lo, hi = min(r["grad_years"]), max(r["grad_years"])
        if not lo <= gy <= hi:
            gaps.append(f"graduation: asks for {lo}{'–' + str(hi) if hi != lo else ''}, yours is {cand['graduation']}")
            caps.append(55)
    if r["gpa"] and cand.get("gpa") and r["gpa"][0] > cand["gpa"]:
        gaps.append(f"GPA: asks {r['gpa'][0]:.2f}+{' (preferred)' if r['gpa'][1] else ''}, yours is {cand['gpa']}")
        if r["gpa"][1]:
            minus += 5
        else:
            caps.append(60)
    yrs, have = job.get("years"), (cand.get("months") or 0) / 12
    if yrs is not None and yrs > max(1, have + 0.5):
        gaps.append(f"asks {yrs}+ years of experience")
        if yrs <= 2:
            minus += 8
        else:
            caps.append(50 if yrs <= 4 else 30)
    bonus = 0
    langs = set(cand.get("languages") or [])
    for lang, k in r["languages"].items():
        if lang in langs:
            bonus = max(bonus, 4 if k == "req" else 3)
            matched.append(lang.title())
        elif k == "req":
            gaps.append(f"asks for {lang.title()}")
            caps.append(60)
    held = set(cand.get("licenses") or [])
    for name, when in r["licenses"].items():
        if name in held:
            continue
        if when == "held":
            gaps.append(f"asks you to hold the {name}")
            caps.append(60)
        else:
            notes.append(f"you'd take the {name} on the job")
    if basis == "title":
        caps.append(70)
        notes.append("no description: judged by title only")
    parts = {"skills": round(p_skills), "preferred": round(p_pref), "role": round(p_role), "field": round(p_field), "industry": round(p_ind),
             "bonus": bonus, "minus": -minus}
    total = max(0, min(100, round(p_skills + p_pref + p_role + p_field + p_ind + bonus - minus)))
    if caps:
        total = min(total, min(caps))
    grade, label = next((g, l) for t, g, l in GRADES if total >= t)
    return {"fit": total, "grade": grade, "label": label, "track": tr, "track_strength": round(strength, 2), "parts": parts,
            "matched": matched[:12], "partial": partial[:8], "missing": (missing + [x for x in x2 if x not in missing])[:10],
            "missing_required": missing[:10], "gaps": gaps, "notes": notes, "basis": basis}


def summary(d: dict) -> str:
    """One line for lists: the grade and what decides it."""
    bits = [f"{d['grade']} {d['label']}"]
    if d.get("gaps"):
        bits.append("; ".join(d["gaps"][:2]))
    if d.get("missing_required"):
        bits.append("missing " + ", ".join(d["missing_required"][:3]))
    return " · ".join(bits)
