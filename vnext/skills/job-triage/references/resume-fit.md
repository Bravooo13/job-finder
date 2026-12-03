# Resume fit: the scoring standard

**Resume fit** answers one question: *does this resume meet what this posting asks for?* It's a
number from 0 to 100 with a grade from A to D. It works the same for every kind of role (data science,
analytics, quant, wealth management, banking, consulting, economics, risk, product…), so a quant or
wealth-management internship ranks next to a data internship whenever the resume backs it.

`jobfinder/fit.py` computes it. `python -m jobfinder fit JOB_ID` explains one job, and
`jobs --sort fit --min-fit 65` lists jobs by it. When you judge a posting by hand, use the same
rules and the same report format (end of this page). If you change a rule, change it in both
places and bump `VERSION` in `fit.py`; every job is then rescored.

Three numbers, kept apart:

| Number | Answers | From |
| --- | --- | --- |
| **Fit** (this page) | Do I qualify, and how strongly? | the resume vs the posting's qualifications |
| Match score (`score`) | Is it what I'm searching for? | `searches.yaml` titles, keywords, places (`match.py`) |
| Visa (`visa`) | Can I take it? | the posting's sponsorship wording (`classify.py`) |

Fit never looks at visa, place or pay. Filter on those separately.

## 1. The evidence (what the resume shows)

`private/fit.yaml` holds the candidate's evidence. `fit --build` writes it from
`private/files/resume.txt` (the resume as plain text) and `profile.yaml`:

| Item | How it's read |
| --- | --- |
| `skills` | Each skill in the vocabulary (`SKILLS` in `fit.py`, about 90). **used** = named in an experience, project, thesis or research bullet (counts 1.0). **listed** = only in a skills line or coursework (counts 0.8). |
| `level`, `graduation`, `gpa` | The current program (bachelors / masters / phd / mba), its expected graduation (YYYY-MM), and the GPA in profile.yaml. |
| `fields` | Majors count 1.0, minors 0.5 (data science, statistics, mathematics, computer science, economics, finance, business, accounting, engineering, physics, operations research). |
| `months` | Months of work, from profile.yaml `experience`. |
| `domains` | Industries worked in, from each job's company and bullets (finance, consulting, healthcare, tech…). |
| `languages`, `licenses` | Languages besides English; licenses held (SIE, Series 7, CFA…). |
| `extra`, `ignore` | The owner's own: skills to add that the resume implies but doesn't name (`econometrics: listed`), and skills not to count. `--build` keeps them. |

A skill the resume doesn't show counts **half** when a related one is there (`RELATED`: PyTorch ←
TensorFlow or deep learning, Spark ← SQL or pandas, Tableau ← Power BI, causal inference ←
econometrics…). Nothing else counts. Never add a skill to `extra` that the owner hasn't claimed.

## 2. Reading the posting

1. **Sections.** Heading lines (up to 5 words, or up to 12 ending in a colon, naming no skill)
   decide what follows: *requirements* (Qualifications, Requirements,
   What you'll need, About you, Skills…), *preferred* (Preferred, Nice to have, Bonus, Pluses…),
   *responsibilities* (What you'll do, The role…), *other* (Benefits, About us, EEO…). Inside
   requirements, a line saying "preferred", "a plus", "nice to have" or "bonus" counts as preferred.
   A posting with no headings: lines that read like a requirement ("experience with", "proficiency
   in", "knowledge of", "degree", "must"…) count as required; the rest is context.
2. **Skill groups.** Each required or preferred line gives one group per skill. A line that lists
   alternatives ("Python, R, or SQL", "such as Tableau or Power BI", "e.g.", "/") gives a single
   *any-of* group, met by the best one the candidate has.
3. **Basis**, shown with every score:
   - **requirements**: the posting has required skills (best).
   - **description**: there's no requirement list, so the skills it names are used, plus the role's
     core skills.
   - **title**: there's no description; the role's core skills stand in. Run `fit --fetch N` to read
     the descriptions Workday and SmartRecruiters leave out of their job lists.
4. **Eligibility facts**, from the requirement lines and the title:
   - the degree levels accepted;
   - undergraduates only ("rising seniors", "pursuing a bachelor's");
   - fields of study (the lines after "degree in:" count too) and "or related field";
   - the graduation window ("graduating between December 2027 and June 2028", "Class of 2028");
   - a minimum GPA;
   - years of experience asked;
   - languages asked ("fluent in Mandarin");
   - licenses (SIE, Series 7/63/65/66, CFA, CFP, CPA, FRM). For each one: must you **hold** it
     already, or get it on the job ("must obtain within 120 days", "we sponsor")?

## 3. Match points (100)

| Part | Points | Rule |
| --- | --- | --- |
| Required skills | 45 | Average credit over the required groups (used 1.0, listed 0.8, related 0.5 × that, none 0), **pulled toward 40%** when the posting names few skills we know: `(coverage × n + 0.4 × 2) / (n + 2)`. A posting naming one skill tells us little; one naming eight, a lot. |
| Preferred skills | 10 | Average credit over the preferred groups. If none are listed, the required coverage counts. |
| Role | 25 | How well the resume backs this kind of role: its coverage of the role's core skills (table below). An unknown role ("Other") gets 0.3. |
| Field of study | 10 | The best of the candidate's fields for the fields asked (1.0 same field; partial for near fields, below). "Related field" gives at least 0.6 to any quantitative field. No field asked: 0.7. |
| Industry | 10 | Worked in the employer's industry 1.0; in a near one (quant ↔ finance, fintech ↔ finance/tech, insurance ↔ finance) 0.7; unknown industry 0.6; else 0.4. |
| Language bonus | +3 / +4 | The posting asks for a language the candidate speaks (+4 required, +3 preferred). |

The role comes from the title. When the title says nothing ("Analyst Intern"), it comes from the
skills the posting asks for (two or more of a role's core skills), and failing that from the
employer's industry (an economic-consulting firm makes it Consulting).

## 4. Eligibility: caps and deductions

A cap is a hard "probably not": the score can't go above it. A deduction is a soft one.

| Finding | Effect |
| --- | --- |
| Senior / staff / manager title, or 5+ years asked | cap 30 |
| Asks 3–4 years of experience | cap 50 |
| Asks 2 years (more than the candidate has) | −8 |
| PhD only (title or requirements; "MS/PhD" is not PhD only) | cap 35 |
| MBA only | cap 45 |
| Undergraduates only, and the candidate is in a graduate program | cap 60 |
| Graduation window doesn't include the candidate's | cap 55 |
| Minimum GPA above the candidate's (a *required* minimum) | cap 60 (preferred: −5) |
| A language required that the candidate doesn't speak | cap 60 |
| A license the candidate must already hold | cap 60 (one you get on the job is only a note) |
| Level not stated ("mid") | −10, and a note to check it isn't for experienced people |
| No description (basis: title) | cap 70 |

## 5. Grades

| Grade | Fit | Means | Do |
| --- | --- | --- | --- |
| **A**, Strong fit | 80–100 | Meets nearly every requirement in a role the resume backs | Apply first |
| **B**, Good fit | 65–79 | Meets most; one or two skills partly or missing | Apply; tailor the resume toward the gaps it can honestly cover |
| **C**, Stretch | 50–64 | Real gaps, or the posting says too little | Read it; apply only if the gaps are small or the company matters |
| **D**, Weak fit | 0–49 | Missing core skills, or a hard "no" (PhD only, senior, wrong graduation year) | Skip |

When picking jobs for the owner, start from A and B jobs that are also visa-friendly and in their
level and places. Read each posting before queuing: a score is a sorting aid, not a verdict.

## 6. Roles and their core skills

| Role | Core skills (used for the Role part, and as stand-ins with no description) |
| --- | --- |
| Data science & ML | Python, SQL, statistics, machine learning, pandas |
| Data & business analytics | SQL, Excel, data visualization, Python, statistics |
| Data engineering | Python, SQL, ETL/pipelines, Spark, cloud |
| Quant research & trading | Python, probability, statistics, time series, machine learning, C++ |
| Wealth & asset management | financial markets, portfolio management, Excel, investment research, client service |
| Banking & investing | Excel, financial modeling, valuation, accounting, financial markets |
| Consulting & strategy | Excel, PowerPoint, market research, financial modeling, data visualization |
| Economics & research | econometrics, statistics, Stata, R, Python |
| Risk & compliance | risk analysis, Excel, SQL, statistics |
| Product | SQL, A/B testing, data visualization, project management |
| Software engineering | Java, JavaScript, algorithms, Git, Python |
| Hardware & engineering | engineering design (CAD, circuits), MATLAB, C++ |
| Accounting | accounting, audit, tax, Excel |
| Operations | supply chain, Excel, project management, SQL |
| Marketing & sales | marketing, sales, market research, data visualization |
| Other | none (role part 0.3) |

Wealth and asset management is read from the title (wealth, private bank, private client,
financial advisor, asset/investment management, portfolio). Data engineering is read from "data
engineer", "analytics engineer" or "ETL". Every other role comes from `classify.role_type`.

## 7. Near fields of study (credit for the field asked, by the candidate's field)

| Asked | Counts partly |
| --- | --- |
| Statistics | data science 0.8, mathematics 0.7, economics 0.5 |
| Mathematics | statistics 0.7, physics 0.7, data science 0.5, computer science 0.5, economics 0.4 |
| Computer science | data science 0.7, engineering 0.5, mathematics 0.4 |
| Data science / analytics | statistics 0.8, computer science 0.7, mathematics 0.6, economics 0.4 |
| Economics | finance 0.6, business 0.5, statistics 0.4 |
| Finance | economics 0.8, business 0.7, accounting 0.6 |
| Business | economics 0.8, finance 0.8, accounting 0.7 |
| Quantitative field / STEM | data science, statistics, mathematics, CS, physics, engineering, OR 1.0; economics 0.8; finance 0.6 |

## 8. The report (by hand or from `fit JOB_ID`)

```
<Title> at <Company>
  Fit 78: B Good fit · Quant research & trading · judged by requirements
  Points: skills 33, preferred 7, role 18, field 10, industry 7
  Has: Python, statistics, time series & forecasting, financial markets
  Partly: probability
  Missing: C++
  Gaps: none
  Notes: you'd take the SIE on the job
```

Say what the score is based on, the two or three things that decide it, and what would raise it
(a skill to show in a tailored resume, if it's true). Never claim a skill the resume doesn't show.
