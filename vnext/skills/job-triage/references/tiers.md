# Focus and tiers: the standard

Two separate questions, never mixed:

- **Resume fit** ([resume-fit.md](resume-fit.md)): *do I qualify?* It's about the owner.
- **Tier**: *how good is this company and this opportunity?* It's about the job alone: the employer's
  reputation, the pay, the company's size, its sponsorship record, and the internship program. It never
  looks at the owner's resume.

The best targets are high on both: Tier 1 with fit A or B. A Tier 1 job with a low fit is a reach; a
Tier 3 job with a high fit is a safe one. The **focus** decides which jobs get a tier at all.

| File | Holds | Who changes it |
| --- | --- | --- |
| this page | the rules and why | any agent, with the code |
| `config/tiers.yaml` | the numbers: points, tier cut-offs, pay bands, size bands, the elite employer list | any agent (shared, no personal data) |
| `private/focus.yaml` | what they look for **now**: job types, season, roles, country, visa, minimum fit, places, dream and avoid companies | the owner, or an agent on their word |
| `jobfinder/tier.py` | the code (bump `VERSION` when a rule changes) | |

`python -m jobfinder focus` shows the focus and the count in each tier; `jobs --tier 1` lists
Tier 1; `fit JOB_ID` explains a job's fit and tier. Everything is recomputed whenever fits are
(after `find`, `jobs`, `dashboard`), because H-1B data and company sizes change too.

## 1. Focus: which jobs count now

A job is **in focus** when it passes every line of `private/focus.yaml`. Jobs out of focus stay in
the database (switching to full-time later needs no new search), but lists and the dashboard hide them
by default. `--everything` or "Everything found" shows them, each with its reason.

| Line | A job is out when |
| --- | --- |
| `avoid` | the company is on it |
| `job_types` | its job type (internship / full_time / part_time / contract) isn't listed |
| `roles.main` + `roles.also` | its kind of role (the resume-fit track) is in neither list, unless it's a dream company |
| `visa: friendly` | it says "no sponsorship" or "citizens only" |
| `min_fit` | its resume fit is below it |
| `seasons` | it names only other seasons ("Summer 2026", a "2028 … Internship" title); naming none is fine |
| `country: US` | its place is outside the US (location, or a title like "Analyst Intern - Brazil") |

**To look for full-time later:** `job_types: [full_time]`, `seasons: []`, and maybe new roles.
The pay bands switch to full-time pay by themselves.

## 2. Tier points (100): the company and the opportunity

| Part | Points | Rule |
| --- | --- | --- |
| Reputation | 35 | **elite** (list in `tiers.yaml`: top quant firms, big tech, bulge-bracket and elite boutique banks, top asset managers, MBB and the economic-consulting firms, the Fed and research institutes) 35 · **known** (the employers `classify.py` knows by industry, plus `known` in `tiers.yaml`) 24.5 · **established** (50+ H-1B approvals or 150+ open postings) 15.75 · other 7 |
| Pay | 25 | hourly equivalent (a year = 2,080 hours), the posted range's middle. Internships: $55+ 25 · $45+ 21.75 · $35+ 18.25 · $25+ 13.25 · $18+ 8.25 · less 3.25. Full-time: $72+/h (≈ $150k) 25 · $58+ 21.75 · $48+ 18.25 · $38+ 13.25 · $29+ 8.25 · less 3.25. **Not posted** (most internships): judged by the employer, since top firms pay top rates: elite 21.25 · known 15 · others 11.25 |
| Company size | 15 | H-1B approvals in the newest year on file, or open postings on its board: 500 / 300+ 15 · 50 / 80+ 12 · 5 / 20+ 9 · 1 / 5+ 6 · else 3.75. Elite and known employers count as at least 12. A short name finds its longer filing name ("Meta" → "Meta Platforms") |
| Visa record | 15 | says it sponsors, or OPT/CPT welcome: 15 · not stated, 10+ H-1B approvals: 12 · some approvals: 9 · no history: 5.25 |
| Program | 10 | return offers or full-time conversion named: 6 · a structured program (named program, academy, cohort, rotations, training, mentorship, intern events): 4 · both: 10 · neither, or no description yet: 3 |
| Dream company | +8 | on top, for a company on the owner's `dream` list |

Roles and how fresh a posting is are **not** tier points: they're filters (the focus). Preferred
places aren't either: `places` in focus.yaml is for picking by hand (`jobs --place "City"`), and the
code doesn't filter or sort by it. Fit isn't a tier point.

## 3. Tiers

| Tier | Points | Means |
| --- | --- | --- |
| **Tier 1** | 70+ | A top opportunity: a famous or well-paying employer with a strong sponsorship record |
| **Tier 2** | 50–69 | A solid company and opportunity |
| **Tier 3** | under 50 | Smaller or less-known, or the posting says little: worth it when the fit is high |

## 4. Using it

- "Apply to the best ones" / picking for them: start with Tier 1 and 2 jobs whose fit is A or B
  (`jobs --tier 2 --min-fit 65`), at most two roles per company, and read each posting first (the
  triage skill's rules). Mention reaches (Tier 1, fit C) separately: they're their call.
- Reporting a shortlist: tier and points, fit and grade, and the `why` line ("top employer · pays
  about $64/hour · OPT/CPT welcome · return offers").
- Changing what counts as elite, a pay band or a cut-off: edit `config/tiers.yaml`. Changing what
  they look for: `private/focus.yaml`, on their word. Changing a rule: `tier.py`, this page, and bump
  `VERSION`.
