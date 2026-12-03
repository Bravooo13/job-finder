# Try Job Finder

A job search toolkit that runs on your own computer. It finds internships and jobs, sorts them by
fit, tier and visa friendliness, and can fill in applications in a real browser. Your data never
leaves your computer.

**Repo:** https://github.com/Bravooo13/job-finder

## What you need

- A Mac, Windows or Linux computer
- Python 3.10 or newer (check with `python3 --version`, or `py --version` on Windows; get it from
  https://www.python.org/downloads/ and on Windows tick "Add python.exe to PATH")
- About 1 GB free disk space
- Optional but recommended: [Claude Code](https://claude.com/claude-code), so an AI agent can set it up and run it with you

## 1. Get the folder

With git:

```bash
git clone https://github.com/Bravooo13/job-finder.git
cd job-finder/vnext
```

Without git: download https://github.com/Bravooo13/job-finder/archive/refs/heads/main.zip, unzip
it, and open a terminal in the `job-finder-main/vnext` folder.

## 2. Install (once, a few minutes)

Mac or Linux:

```bash
bash scripts/setup.sh
source .venv/bin/activate
```

Windows (Command Prompt, in the `vnext` folder; PowerShell blocks the second line unless you
first run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`):

```bat
scripts\setup.bat
.venv\Scripts\activate
```

The commands after this are the same on every system. On Windows, write paths with `\`
(`private\files\resume.pdf`). Two extras are Mac only: the daily `schedule` (on Windows, use Task
Scheduler instead) and letting it create job-site accounts (`accounts: true`).

This creates a private folder, `vnext/private/`, for your profile, resume and job database. It
stays on your computer and is never uploaded.

## 3. Set it up

**Easiest, with Claude Code:** open Claude Code in the `vnext` folder, then paste in everything
below the line in `START-PROMPT.md`. Claude asks for your resume and a few questions (work
authorization, what jobs you want, where), fills in your files, runs the first search, and shows
you its top picks.

**By hand:** fill in these files in `private/`, then run the commands below.
- `profile.yaml`: your details
- `searches.yaml`: the jobs you're looking for
- `focus.yaml`: what you want right now
- `files/resume.pdf`: your resume
- `files/resume.txt`: your resume, pasted as text

```bash
python -m jobfinder fit --build
python -m jobfinder find --simplify
python -m jobfinder jobs
python -m jobfinder dashboard        # then open private/output/dashboard.html
```

The full guide is in `vnext/README.md`.

## Good to know

- Nothing is submitted until you say so. Applications are filled and checked first, and you
  send them with `send-ready`.
- It never types your passwords or solves CAPTCHAs. When a site needs you, it leaves the browser
  window open for you.
- Get updates later with `git pull`, run in the `job-finder` folder.
