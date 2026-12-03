---
name: job-triage
description: Sort found jobs for an international (F-1 OPT/CPT) or any candidate - scores, visa signals, level, place - and save or dismiss them with the jobfinder toolkit. Use after a job search or when asked which jobs to apply to.
---

# Job triage

```bash
python -m jobfinder focus                                   # what they look for now, and jobs per tier
python -m jobfinder jobs --tier 1 --status new --limit 40   # their focus, best tier first (--everything: all jobs)
python -m jobfinder jobs --min-fit 65 --sort fit --status new
python -m jobfinder fit JOB_ID ...    # why a job fits or doesn't: has, partly, missing, gaps
python -m jobfinder fit --fetch 300   # read descriptions Workday / SmartRecruiters leave out, then rescore
python -m jobfinder save JOB_ID ...   # add to the owner's To apply list
python -m jobfinder unsave JOB_ID ... # take off the list
python -m jobfinder dismiss JOB_ID    # never show again
python -m jobfinder to-apply          # the list, and where each job is
```

## Focus and tiers (`jobfinder/tier.py`): which jobs, and how good the opportunity is
`private/focus.yaml` says what they look for now (job types, season, their main and also roles,
country, visa, minimum fit). Jobs outside it are hidden, not deleted. Each job in focus gets
**Tier 1 / 2 / 3 for the company and the opportunity only**: reputation 35, pay 25, company size 15,
sponsorship record 15, program (return offers, structured program) 10, plus a bonus for their dream
companies. It never uses their fit: fit is the separate "do I qualify" number. Best targets: Tier 1-2
with fit A or B (`jobs --tier 2 --min-fit 65`). **The standard is [references/tiers.md](references/tiers.md)**;
the numbers and the elite employer list are in `config/tiers.yaml`. Change the focus only on their word.

## Resume fit (0-100, A-D, `jobfinder/fit.py`)
How well the resume meets what the posting asks for, in any field: data, quant, wealth management,
banking, consulting, economics, risk, product. Required skills 45, preferred 10, role 25, field of
study 10, industry 10; then eligibility caps it (PhD only, undergraduates only, graduation year,
minimum GPA, years asked, senior, licenses to hold, languages). **The standard is
[references/resume-fit.md](references/resume-fit.md)**: read it before judging fit by hand, and
report in its format. A 80+, B 65-79, C 50-64, D under 50. The owner's evidence is
`private/fit.yaml` (`fit --build` after the resume changes; their `extra` skills stay).

## Match score (0-100, `jobfinder/match.py`)
How close a posting is to their saved searches: title, keywords, level, place. Use it to tell what they
are *looking for* from what they *qualify for*. Both are sorting aids, not verdicts: read the description.

## Visa signals (`jobfinder/classify.py`, the sentence that triggered it is kept as `visa_note`)
| Value | Means | Do |
| --- | --- | --- |
| `sponsors` | says it sponsors (H-1B, "visa sponsorship available") | good |
| `opt_cpt` | welcomes OPT/CPT or international students | good |
| `unknown` | says nothing | fine: most companies don't say; check H-1B history if it matters |
| `no_sponsorship` | "unable to sponsor", "must be authorized without sponsorship now or in the future" | dismiss for an F-1 candidate who needs H-1B later, unless the owner says internships are fine |
| `citizens_only` | US citizen, security clearance, ITAR "U.S. person" | dismiss for non-citizens |

"Visa-friendly" = sponsors + opt_cpt + unknown.

## Dismiss when
Citizens only or clearance; senior roles or 3-5+ years required for an intern/new-grad search; a
place the owner ruled out; video-only or email-only applications if they don't want them; a company
limit already reached (some allow 3 applications in 30 days).

## Output
A short list: title, company, place, score, visa, one line on why. When you go over jobs with the
owner, the ones they say yes to go on their **To apply** list (`save`); they can also add and remove
them themselves with the buttons on the dashboard (`python -m jobfinder serve`, tab To apply). For a
request like "queue ten Chicago jobs", use `jobs --place Chicago --tier 2 --status new`, read them, and `save` the ten you'd pick. Pick across
all the roles in their focus (main and also), not only the main field: an "also" role with an A or B fit is a real option.
Before a job goes on any shortlist, read its description for sponsorship and eligibility lines yourself.

## Picking for them
**Default: show your picks and queue only the ones they say yes to.** The exception is when they have
told you to pick and apply on your own (in words, or in `private/USER.md`): then pick them
yourself with the rules above: visa-friendly (prefer known H-1B sponsors, `jobs --visa h1b`), their
level and places, Tier 1-2 with fit A or B first, read each description, at most two roles per company and about 10
per round. `save` your picks so they show on their list, then queue them (`auto-apply`) without
waiting for a yes, and tell them what you picked and why in your report.
