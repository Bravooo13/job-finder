"""Paths and settings. Everything personal lives in private/ (gitignored)."""
from __future__ import annotations

import os
import pathlib
import shutil
from typing import Any

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
PRIVATE = pathlib.Path(os.environ.get("JOBFINDER_PRIVATE", ROOT / "private"))
CONFIG = ROOT / "config"
DB_PATH = PRIVATE / "jobfinder.db"
BROWSER_PROFILE = pathlib.Path(os.environ.get("JOBFINDER_PROFILE") or PRIVATE / "browser-profile")  # persistent Chrome profile: your sign-ins (Workday, Handshake) live here. Keep one: the owner doesn't want copies (JOBFINDER_PROFILE is for tests)
FILES = PRIVATE / "files"  # resume.pdf, cover letters
OUTPUT = PRIVATE / "output"  # dashboard.html, screenshots


def ensure_private() -> None:
    """Creates private/ with copies of the example files on first use."""
    for d in (PRIVATE, FILES, OUTPUT):
        d.mkdir(parents=True, exist_ok=True)
    for name in ("profile", "settings", "searches", "focus"):
        target = PRIVATE / f"{name}.yaml"
        if not target.exists():
            shutil.copy(CONFIG / f"{name}.example.yaml", target)


def _load(name: str) -> dict[str, Any]:
    path = PRIVATE / f"{name}.yaml"
    if not path.exists():
        path = CONFIG / f"{name}.example.yaml"
    return yaml.safe_load(path.read_text()) or {}


def profile() -> dict[str, Any]:
    p = _load("profile")
    p.setdefault("custom", [])
    return p


def settings() -> dict[str, Any]:
    s = {
        "submit": "sure",  # sure | review | fill | always
        "consent": False,
        "check_first": True,
        "pause_seconds": 20,
        "submit_watch_seconds": 60,
        "driver": "playwright",  # playwright | selenium
        "headless": False,
        "keep_open_seconds": 0,
        "keep_captcha_tabs": False,  # a CAPTCHA after Submit: close the tab and report it (True: leave it open for you)
        "code_wait_minutes": 10,  # how long a code page waits for the emailed code
        "platforms": None,  # None = every platform whose automation is "full" or "fill"
        "cover_letters": "required",  # required | always | never
        "accounts": False,  # make job-site accounts (passwords in the Keychain); the owner's setting
    }
    s.update(_load("settings"))
    return s


def focus() -> dict[str, Any]:
    """What the owner is looking for now (private/focus.yaml): job types, season, roles, country, visa, places."""
    return _load("focus")


def searches() -> list[dict[str, Any]]:
    return _load("searches").get("searches", [])


def save_profile(p: dict[str, Any]) -> None:
    ensure_private()
    (PRIVATE / "profile.yaml").write_text(yaml.safe_dump(p, sort_keys=False, allow_unicode=True))
