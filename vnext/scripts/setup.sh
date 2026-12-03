#!/usr/bin/env bash
# One-time setup on a new computer (macOS, Linux, or Windows in Git Bash). Run from the vnext/ folder:
# bash scripts/setup.sh   (Windows Command Prompt: scripts\setup.bat)
set -euo pipefail
cd "$(dirname "$0")/.."
PY=""
for c in python3 python py; do  # on Windows, "python3" can be the Microsoft Store stub
  if command -v "$c" >/dev/null 2>&1 && "$c" -c "import sys; sys.exit(sys.version_info < (3, 10))" 2>/dev/null; then PY="$c"; break; fi
done
[ -n "$PY" ] || { echo "Python 3.10+ wasn't found. Install it from https://www.python.org/downloads/"; exit 1; }
"$PY" -m venv .venv
if [ -f .venv/Scripts/activate ]; then . .venv/Scripts/activate; else . .venv/bin/activate; fi  # Windows | macOS, Linux
pip install -q -r requirements.txt
python -m playwright install chromium
python -m jobfinder init
echo
echo "Done. Next:"
echo "  1. Fill private/profile.yaml, searches.yaml and focus.yaml (their values are only examples)"
echo "  2. Put your resume at private/files/resume.pdf and its text at private/files/resume.txt"
echo "  3. . .venv/bin/activate && python -m jobfinder fit --build && python -m jobfinder find --simplify"
echo "Or open Claude Code in this folder and paste START-PROMPT.md: it does the steps above with you."
