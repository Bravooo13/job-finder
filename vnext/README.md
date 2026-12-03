# Job Finder vnext

Find jobs, sort them, and apply to them from your own computer with a real browser
(Playwright or Selenium). Plain Python, one SQLite file, a static HTML dashboard, and a set of
agent skills any Claude account can load. Your data stays in `private/` and never leaves your
computer.

You can run it yourself from the terminal, or (the way it's meant to be used) let an AI agent
such as Claude Code run it for you while you answer its questions.

## What you need

- macOS, Windows or Linux, Python 3.10+, about 500 MB for the browser Playwright downloads.
  Windows: run `scripts\setup.bat` instead of `bash scripts/setup.sh`, and activate with
  `.venv\Scripts\activate`. `schedule` and `accounts: true` are macOS only.
- Your resume as a PDF, and the same resume as plain text (copy and paste is fine).
- Optional: Google Chrome, only if you pick the Selenium driver.

## Set up (once)

```bash
git clone https://github.com/Bravooo13/job-finder.git
cd job-finder/vnext
bash scripts/setup.sh          # makes .venv, installs packages and Chromium, creates private/
source .venv/bin/activate
python -m pytest -q            # optional: all 54 should pass (about 7 minutes)
```

`setup.sh` creates `private/` with copies of the templates in `config/`. Fill them in:

| File | What to put there |
| --- | --- |
| `private/profile.yaml` | Everything forms ask: name, contact, address, school, degree, GPA, work authorization, EEO choices, and your schools and jobs (`education`, `experience`). Forms are answered only from this file, your saved answers and your resume. |
| `private/searches.yaml` | The job titles, keywords, levels and places to look for. The template's search is only an example. |
| `private/focus.yaml` | What you want right now: internship or full-time, season, kinds of role (the ids are listed in the file), country, visa, minimum fit. Jobs outside it are hidden, not deleted. The template's values are only an example. |
| `private/settings.yaml` | How applying behaves. The defaults are safe: forms are checked first, nothing is sent until you run `send-ready`, consent boxes are left to you. |
| `private/files/resume.pdf` | The resume attached to applications. |
| `private/files/resume.txt` | Your resume as text, for resume fit. Then run `python -m jobfinder fit --build`. |

Work-authorization answers matter most; `skills/application-answers/` explains what each wording
on a form means.

## Try it

```bash
python -m jobfinder find --simplify        # first time: Simplify's internship/new-grad lists (seconds), learns ~700 company boards
python -m jobfinder find                   # scans every board it knows: ~10 minutes, tens of thousands of jobs with full text
python -m jobfinder jobs                   # jobs in your focus, best tier first (add --visa friendly, --min-fit 60)
python -m jobfinder fit JOB_ID             # why a job got its fit and tier
python -m jobfinder save JOB_ID JOB_ID     # put jobs on your To apply list
python -m jobfinder dashboard              # then open private/output/dashboard.html
python -m jobfinder serve                  # the same dashboard on http://127.0.0.1:3838 with To apply buttons
```

Applying, when you're ready:

```bash
python -m jobfinder queue --saved          # queue your To apply list
python -m jobfinder apply                  # opens a browser window and fills each form; nothing is submitted yet
python -m jobfinder status                 # what's ready, and the questions only you can answer
python -m jobfinder answer "Question as on the form" "Your answer"
python -m jobfinder send-ready             # then `apply` again to submit the ones that are ready
```

Keep the browser window open while it works: sign-ins, emailed codes and CAPTCHAs are yours to do
there. `python -m jobfinder --help` lists every command (tracking, cover letters, H-1B data, a
daily schedule, finding new company boards).

Coming from the v1 web app: `python -m jobfinder import-v1 ../data/job-finder.db`.

## With an AI agent

Open Claude Code in this `vnext/` folder and paste the prompt in [START-PROMPT.md](START-PROMPT.md).
The agent reads [CLAUDE.md](CLAUDE.md) (how everything works, the safety rules) and the skills in
`skills/` ([skills/README.md](skills/README.md) says how to load them into Claude Code or the
Claude apps). It runs the commands above, shows you its picks, and asks you everything at once.

## What it will never do for you

Type your passwords or solve CAPTCHAs. It creates job-site accounts only with `accounts: true`,
ticks consent boxes only with `consent: true`, and types an emailed code only when you give it
one or set `email_codes: true` (all in `private/settings.yaml`). It never
presses Submit twice on the same application: when it can't tell whether a Submit went through,
the application shows "Sent? Check" and you check your email.

On LinkedIn, Indeed and Handshake it only finds jobs, slowly; you apply through the company's own
site.

## Don't share `private/`

It holds your profile, resume, database and browser sign-ins, and it is gitignored. If you fork
this repo, keep it that way.
