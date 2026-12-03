"""Finding company job boards Job Finder doesn't know yet, so every later `find` scans them.

- guess(names): company names -> their Greenhouse / Lever / Ashby boards, kept only when the board exists,
  has postings and (Greenhouse, which names its boards) is called like the company.
- h1b_names(...): H-1B sponsors in chosen sectors (USCIS data, `h1b`) with no board here yet.
- from_links(text): any text with job links (web search results, lists) -> boards_in_text.
- still_open(url): whether a Greenhouse / Lever / Ashby posting is still live (checked before queuing).
"""
from __future__ import annotations

import re
import urllib.error
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

from . import feeds, store

SUFFIX = re.compile(r"\b(the|inc|incorporated|llc|l\.?l\.?c|lp|l\.?p|llp|ltd|limited|corp|corporation|company|co|plc|holdings?|group|"
                    r"usa|us|u\.s\.|america|north america|services|technologies|technology|international|global|enterprises?|"
                    r"job board|jobs|careers?|hiring|board)\b\.?", re.I)
# Body shops and staffing firms fill H-1B lists but rarely post internships on these boards.
SKIP = re.compile(r"cognizant|infosys|tata consult|wipro|hcl |tech mahindra|capgemini|accenture|deloitte|ernst|kpmg|pricewaterh|"
                  r"mphasis|ltimindtree|larsen|igate|syntel|hexaware|virtusa|mindtree|staff|solutions inc|consult", re.I)


def slugs(name: str) -> list[str]:
    """Likely board tokens for a company name: "Two Sigma Investments, LP" -> twosigmainvestments, twosigma, two-sigma…"""
    base = re.sub(r"[^a-z0-9 &-]", " ", SUFFIX.sub(" ", name.lower().replace("&", " and ")))
    words = [w for w in base.split() if w not in ("and", "-")]
    if not words:
        return []
    out = ["".join(words), "-".join(words)]
    if len(words) > 1:
        out += ["".join(words[:2]), "-".join(words[:2])]
    if len(words[0]) >= 6:
        out.append(words[0])
    return [s for s in dict.fromkeys(out) if len(s) >= 4]


def _flat(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", SUFFIX.sub(" ", (s or "").lower()))


def _probe(name: str) -> Optional[dict]:
    """The first real board for this company, or None."""
    want = _flat(name)
    for tok in slugs(name):
        q = urllib.parse.quote(tok)
        try:  # Greenhouse names each board: keep it only when the name matches the company
            b = feeds._get(f"https://boards-api.greenhouse.io/v1/boards/{q}", timeout=10)
            got = _flat(b.get("name", "")) if isinstance(b, dict) else ""
            # The board's name and the company's must agree on most of their letters, not just a short start.
            if got and min(len(got), len(want)) >= 4 and (got.startswith(want) or want.startswith(got)) and min(len(got), len(want)) / max(len(got), len(want)) >= 0.6:
                jobs = feeds._get(f"https://boards-api.greenhouse.io/v1/boards/{q}/jobs", timeout=10)
                if isinstance(jobs, dict) and jobs.get("jobs"):
                    return {"platform": "greenhouse", "token": tok, "name": b.get("name") or name}
        except (urllib.error.URLError, ValueError, TimeoutError, OSError):
            pass
        # Lever and Ashby boards carry no company name: only the full name as the token counts
        if _flat(tok) != want:
            continue
        for plat, url in (("lever", f"https://api.lever.co/v0/postings/{q}?mode=json&limit=1"),
                          ("ashby", f"https://api.ashbyhq.com/posting-api/job-board/{q}")):
            try:
                d = feeds._get(url, timeout=10)
                if (isinstance(d, list) and d) or (isinstance(d, dict) and d.get("jobs")):
                    return {"platform": plat, "token": tok, "name": name}
            except (urllib.error.URLError, ValueError, TimeoutError, OSError):
                pass
    return None


def guess(names: list[str], workers: int = 16) -> list[dict]:
    with ThreadPoolExecutor(workers) as ex:
        return [b for b in ex.map(_probe, names) if b]


def known_names() -> set[str]:
    out = set()
    for b in store.boards():
        out.add(_flat(b.get("name") or ""))
        out.add(_flat(b["token"]))
    return {x for x in out if x}


def h1b_names(sectors: tuple[str, ...] = ("51", "52", "54"), limit: int = 400, min_approvals: int = 5) -> list[str]:
    """The biggest H-1B sponsors in these NAICS sectors (51 information, 52 finance, 54 tech & science) with no board here yet."""
    known = known_names()
    with store.db() as con:
        rows = con.execute("select name, max(total_approvals) n, naics from h1b group by name order by n desc").fetchall()
    out = []
    for name, n, naics in rows:
        if (n or 0) < min_approvals or not str(naics or "").startswith(sectors) or SKIP.search(name or ""):
            continue
        f = _flat(name)
        if not f or f in known or any(k and (f.startswith(k) or k.startswith(f)) and min(len(k), len(f)) >= 5 for k in known):
            continue
        out.append(name)
        if len(out) >= limit:
            break
    return out


def from_links(text: str) -> list[dict]:
    return feeds.boards_in_text(text)


def still_open(url: str) -> Optional[bool]:
    """True / False for Greenhouse, Lever and Ashby postings; None when it can't tell (other sites, network trouble)."""
    try:
        m = re.search(r"greenhouse\.io/(?:embed/job_app\?for=)?([\w-]+)(?:/jobs/|&token=)(\d+)", url) or re.search(r"[?&]gh_jid=(\d+)", url)
        if m and m.lastindex == 2:
            feeds._get(f"https://boards-api.greenhouse.io/v1/boards/{m.group(1)}/jobs/{m.group(2)}", timeout=15)
            return True
        m = re.search(r"jobs\.(?:eu\.)?lever\.co/([\w-]+)/([0-9a-f-]{36})", url)
        if m:
            feeds._get(f"https://api.lever.co/v0/postings/{m.group(1)}/{m.group(2)}", timeout=15)
            return True
        m = re.search(r"jobs\.ashbyhq\.com/([\w.-]+)/([0-9a-f-]{36})", url)
        if m:
            d = feeds._get(f"https://api.ashbyhq.com/posting-api/job-board/{m.group(1)}", timeout=15)
            return any(m.group(2) in (j.get("jobUrl") or "") or j.get("id") == m.group(2) for j in d.get("jobs", []))
    except urllib.error.HTTPError as e:
        return False if e.code in (404, 410) else None
    except (urllib.error.URLError, ValueError, TimeoutError, OSError, AttributeError):
        return None
    return None
