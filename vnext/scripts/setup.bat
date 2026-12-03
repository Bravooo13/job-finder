@echo off
rem One-time setup on Windows. Run from the vnext folder:  scripts\setup.bat
cd /d "%~dp0\.."
py -3 -m venv .venv 2>nul || python -m venv .venv || goto :nopython
call .venv\Scripts\activate.bat
python -m pip install -q -r requirements.txt || goto :fail
python -m playwright install chromium || goto :fail
python -m jobfinder init
echo.
echo Done. Next:
echo   1. Fill private\profile.yaml, searches.yaml and focus.yaml (their values are only examples)
echo   2. Put your resume at private\files\resume.pdf and its text at private\files\resume.txt
echo   3. .venv\Scripts\activate  then  python -m jobfinder fit --build  and  python -m jobfinder find --simplify
echo Or open Claude Code in this folder and paste START-PROMPT.md: it does the steps above with you.
exit /b 0

:nopython
echo Python 3.10+ wasn't found. Install it from https://www.python.org/downloads/ (tick "Add python.exe to PATH"), then run this again.
exit /b 1

:fail
echo Setup stopped on an error above. Fix it and run scripts\setup.bat again.
exit /b 1
