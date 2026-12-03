"""Focus and tiers: which found jobs matter now, and how good each one is as a whole.

- in_focus(job, ctx): does the job match what the owner looks for now (private/focus.yaml)? -> (bool, why not)
- tier(job, ctx): Tier 1 / 2 / 3 for the company and the opportunity (reputation, pay, size, sponsorship record,
  program), never the owner's fit
  (numbers: config/tiers.yaml; the standard: skills/job-triage/references/tiers.md). Bump VERSION when the rules change.
- context(): the files and lookups both need (focus, rules, H-1B approvals, postings per company), built once per run.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Optional

import yaml

from . import classify, config, geo

VERSION = 6
RULES_FILE = config.CONFIG / "tiers.yaml"
SEASON = re.compile(r"\b(?:summer|fall|autumn|winter|spring)\s*'?(20\d\d|\d\d)\b|\b(20\d\d)\s+(?:summer|fall|winter|spring|intern\w*|co-?op)\b", re.I)
NON_US = re.compile(r"\b(canada|toronto|vancouver|montreal|ontario|united kingdom|\buk\b|london|england|ireland|dublin|germany|berlin|munich|"
                    r"france|paris|netherlands|amsterdam|switzerland|zurich|spain|madrid|india|bangalore|bengaluru|hyderabad|pune|mumbai|"
                    r"singapore|hong kong|china|shanghai|beijing|shenzhen|japan|tokyo|korea|seoul|australia|sydney|melbourne|mexico|brazil|"
                    r"poland|warsaw|israel|tel aviv|emea|apac|latam|europe|brazil|s[aã]o paulo|belgium|brussels|taiwan|taipei|dubai|uae|philippines|vietnam|indonesia|malaysia)\b", re.I)


US_WORDS = re.compile(r"\b(united states|usa|u\.s\.|us|new york|nyc|chicago|san francisco|sf|seattle|boston|austin|los angeles|remote - us|us remote)\b", re.I)
US_STATE = re.compile(r"\b[A-Z][a-z]+(?: [A-Z][a-z]+)*,\s*(?:A[KLRZ]|C[AOT]|D[CE]|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|O[HKR]|PA|RI|S[CD]|T[NX]|UT|V[AT]|W[AIVY])\b")


class _UsMark:
    @staticmethod
    def search(loc: str) -> bool:
        return bool(US_WORDS.search(loc) or US_STATE.search(loc))


US_MARK = _UsMark()


def rules() -> dict:
    return yaml.safe_load(RULES_FILE.read_text()) or {}


def context() -> dict:
    """Everything tiering needs that isn't on the job row."""
    from . import store

    r, f = rules(), config.focus()
    with store.db() as con:
        h1b = {row[0]: row[1] or 0 for row in con.execute("select company_key, total_approvals from h1b")}
        postings = {row[0]: row[1] for row in con.execute("select company_key, count(*) from jobs where company_key is not null group by 1")}
    elite = {classify.company_key(n) for names in (r.get("elite") or {}).values() for n in names}
    # A short company name finds its longer H-1B filing name ("meta" -> "meta platforms"): the biggest one wins.
    longer: dict[str, int] = {}
    for k, n in h1b.items():
        first = k.split(" ")[0]
        if len(first) >= 4 and n > longer.get(first, -1):
            longer[first] = n
    keyset = lambda names: {classify.company_key(n) for n in names or []}  # noqa: E731
    return {"rules": r, "focus": f, "h1b": h1b, "longer": longer, "postings": postings, "elite": elite,
            "known": set(classify.KNOWN) | {classify.company_key(n) for n in r.get("known") or []},
            "dream": keyset(f.get("dream")), "avoid": keyset(f.get("avoid"))}


def key(ctx: dict) -> str:
    """Changes when the rules or the focus change: stored tiers with another key are recomputed."""
    blob = json.dumps([VERSION, ctx["rules"], ctx["focus"]], sort_keys=True, default=str)
    return f"{VERSION}-" + hashlib.sha1(blob.encode()).hexdigest()[:10]


def _h1b(ctx: dict, ck: str) -> int:
    if not ck:
        return 0
    if ck in ctx["h1b"]:
        return ctx["h1b"][ck]
    hit = next((ctx["h1b"][v] for v in classify.company_key_variants(ck) if v in ctx["h1b"]), None)
    if hit is None and " " not in ck:
        hit = ctx["longer"].get(ck)
    return hit or 0


def _track(job: dict) -> str:
    d = job.get("fit_detail") or {}
    return d.get("track") or "other"


def in_focus(job: dict, ctx: dict) -> tuple[bool, str]:
    f = ctx["focus"]
    ck = job.get("company_key") or classify.company_key(job.get("company"))
    if ck in ctx["avoid"]:
        return False, "a company you avoid"
    types = f.get("job_types") or []
    if types and (job.get("job_type") or "full_time") not in types:
        return False, f"not {' / '.join(types)}"
    roles = f.get("roles") or {}
    wanted = set(roles.get("main") or []) | set(roles.get("also") or [])
    if wanted and _track(job) not in wanted and ck not in ctx["dream"]:
        return False, "another kind of role"
    if (f.get("visa") or "friendly") == "friendly" and job.get("visa") in ("no_sponsorship", "citizens_only"):
        return False, "visa: " + ("no sponsorship" if job["visa"] == "no_sponsorship" else "citizens only")
    if job.get("fit") is not None and job["fit"] < (f.get("min_fit") or 0):
        return False, f"resume fit under {f.get('min_fit')}"
    seasons = [str(s) for s in f.get("seasons") or []]
    if seasons:
        text = f"{job.get('title') or ''} {(job.get('description') or '')[:800]}"
        named = {(m.group(1) or m.group(2)) for m in SEASON.finditer(text)}
        named |= set(re.findall(r"(?<!of )\b(20[2-3]\d)\b", job.get("title") or ""))  # "2028 ... Summer Internship"; not "Class of 2028"
        named = {y if len(y) == 4 else f"20{y}" for y in named}
        if named and not named & set(seasons):
            return False, f"season {', '.join(sorted(named))}"
    if (f.get("country") or "") == "US":
        loc = job.get("location") or ""
        if NON_US.search(re.split(r"\s[-–(]\s?", job.get("title") or "", maxsplit=1)[-1]) and not job.get("state"):
            return False, "outside the US"  # "Analyst Intern - Brazil"
        us_place = bool(loc) and bool(geo.places(loc).get("places"))
        if loc and NON_US.search(loc) and not US_MARK.search(loc):
            return False, "outside the US"  # the place list reads "Singapore, Central" as Central, LA: a foreign name needs a clear US one beside it
        if loc and not job.get("state") and not us_place and not re.search(r"remote|united states|\bus\b|\busa\b|anywhere", loc, re.I):
            return False, "outside the US"
    return True, ""


def _pay_hourly(pay: str) -> Optional[float]:
    m = re.findall(r"\$([\d,]+(?:\.\d+)?)", pay or "")
    if not m:
        return None
    vals = [float(x.replace(",", "")) for x in m]
    mid = sum(vals) / len(vals)
    unit = "hour" if "hour" in pay else "year" if "year" in pay else "month" if "month" in pay else "week" if "week" in pay else ""
    return {"hour": mid, "year": mid / 2080, "month": mid / 173, "week": mid / 40}.get(unit)


RETURN_OFFER = re.compile(r"return offers?|full[- ]time (?:offer|conversion|employment|role|position)s? (?:upon|after|following|at the end)|"
                          r"convert(?:ed|ing)? (?:to|into) (?:a )?full[- ]time|pipeline (?:to|for) full[- ]time|path to (?:a )?full[- ]time", re.I)
STRUCTURED = re.compile(r"\b(?:intern(?:ship)? program|summer (?:analyst|associate) program|academy|cohort|rotation(?:al|s)?|"
                        r"mentor(?:s|ship)?|training program|intern (?:events|speaker series|class)|leadership development|networking events)\b", re.I)


def tier(job: dict, ctx: dict) -> dict:
    """{"tier", "points", "parts", "why"} for a job in focus: the company and the opportunity, not the owner's fit."""
    r, pts = ctx["rules"], ctx["rules"]["points"]
    ck = job.get("company_key") or classify.company_key(job.get("company"))
    why, parts = [], {}
    approvals = _h1b(ctx, ck)
    posts = ctx["postings"].get(ck, 0)
    rep = "elite" if ck in ctx["elite"] else "known" if ck in ctx["known"] else "established" if approvals >= 50 or posts >= 150 else "other"
    parts["reputation"] = pts["reputation"] * r["reputation"][rep]
    if rep in ("elite", "known"):
        why.append("top employer" if rep == "elite" else "well-known employer")
    hourly = _pay_hourly(job.get("pay") or "")
    if hourly is None:
        unknown = r["pay"]["unknown"]
        parts["pay"] = pts["pay"] * (unknown.get(rep, 0.45) if isinstance(unknown, dict) else unknown)
    else:
        scale = r["pay"]["internship" if (job.get("job_type") or "") == "internship" else "full_time"]
        parts["pay"] = pts["pay"] * next(s for lo, s in scale if hourly >= lo)
        why.append(f"pays about ${hourly:,.0f}/hour")
    size = next(b["share"] for b in r["size"] if approvals >= b["h1b"] or posts >= b["postings"])
    parts["size"] = pts["size"] * (max(size, r.get("known_size", 0)) if rep in ("elite", "known") else size)
    v = job.get("visa") or "unknown"
    vs = r["visa"]
    share = vs.get(v) if v in ("sponsors", "opt_cpt") else vs["unknown_h1b_10"] if approvals >= 10 else vs["unknown_h1b"] if approvals else vs["unknown"]
    parts["visa"] = pts["visa"] * (share or 0)
    if v in ("sponsors", "opt_cpt"):
        why.append("says it sponsors" if v == "sponsors" else "OPT/CPT welcome")
    elif approvals:
        why.append(f"{approvals} H-1B approvals")
    desc = job.get("description") or ""
    ret, struct = bool(RETURN_OFFER.search(desc)), bool(STRUCTURED.search(f"{job.get('title') or ''} {desc}"))
    ps = r["program"]
    parts["program"] = pts["program"] * min(1.0, (ps["return_offer"] if ret else 0) + (ps["structured"] if struct else 0) or ps["unknown"])
    if ret:
        why.append("return offers")
    elif struct:
        why.append("structured program")
    if ck in ctx["dream"]:
        parts["dream"] = r.get("dream_bonus", 0)
        why.insert(0, "a dream company")
    total = round(min(100, sum(parts.values())))
    t = next(n for n in (1, 2, 3) if total >= r["tiers"][n])
    return {"tier": t, "points": total, "parts": {k: round(x, 1) for k, x in parts.items()}, "why": why[:5]}
