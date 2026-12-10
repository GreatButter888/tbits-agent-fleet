#!/usr/bin/env python3
"""Pull the latest skills from GitHub and relink. Safe to run on a schedule.

  python3 update.py                    run one update now
  python3 update.py --install-schedule  run every 30 min (macOS launchd)
  python3 update.py --remove-schedule   stop the schedule

Skips (and logs why) when: no 'origin' remote, not on main, local
uncommitted changes, or the remote can't fast-forward. If the pulled
skills fail verify.py, it rolls back to the previous commit.
Log: ~/.agent-fleet/update.log
"""
from __future__ import annotations

import argparse
from datetime import datetime
import os
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
LOG = Path.home() / ".agent-fleet/update.log"
LABEL = "com.tbits.agent-fleet-update"
PLIST = Path.home() / "Library/LaunchAgents" / f"{LABEL}.plist"


def git(*args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(ROOT), *args], check=True, capture_output=True, text=True,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}, timeout=120,
    ).stdout.strip()


def log(message: str) -> str:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(f"{datetime.now().isoformat(timespec='seconds')} {message}\n")
    return message


def update() -> str:
    if "origin" not in git("remote").split():
        return "Skipped: no 'origin' remote yet (connect GitHub first)"
    if git("symbolic-ref", "--short", "HEAD") != "main":
        return "Skipped: checkout is not on main"
    if git("status", "--porcelain"):
        return "Skipped: local uncommitted changes (commit or stash them)"
    git("fetch", "--quiet", "origin", "main")
    before, remote = git("rev-parse", "HEAD"), git("rev-parse", "origin/main")
    if before == remote:
        return "Up to date"
    try:
        git("merge", "--ff-only", "--quiet", "origin/main")
    except subprocess.CalledProcessError:
        return "Skipped: local commits diverge from origin/main (push or rebase)"
    checks = subprocess.run([sys.executable, str(ROOT / "verify.py")], capture_output=True, text=True)
    if checks.returncode:
        git("reset", "--hard", "--quiet", before)
        return f"Rolled back {remote[:7]}: verify.py failed\n{checks.stdout}"
    subprocess.run([sys.executable, str(ROOT / "sync.py"), "--install"], capture_output=True)
    return f"Updated {before[:7]} -> {remote[:7]}"


def install_schedule() -> str:
    if platform.system() != "Darwin":
        return ("Not macOS. Add this to `crontab -e` instead:\n"
                f"*/30 * * * * {sys.executable} {ROOT / 'update.py'}")
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    PLIST.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>{LABEL}</string>
  <key>ProgramArguments</key><array>
    <string>{sys.executable}</string><string>{ROOT / 'update.py'}</string>
  </array>
  <key>StartInterval</key><integer>1800</integer>
  <key>RunAtLoad</key><true/>
</dict></plist>
""")
    uid = str(os.getuid())
    subprocess.run(["launchctl", "bootout", f"gui/{uid}", str(PLIST)], capture_output=True)
    subprocess.run(["launchctl", "bootstrap", f"gui/{uid}", str(PLIST)], check=True)
    return f"Scheduled every 30 min: {PLIST}"


def remove_schedule() -> str:
    if PLIST.exists():
        subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}", str(PLIST)], capture_output=True)
        PLIST.unlink()
        return "Schedule removed"
    return "No schedule installed"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--install-schedule", action="store_true")
    group.add_argument("--remove-schedule", action="store_true")
    args = parser.parse_args(argv)
    if args.install_schedule:
        print(install_schedule())
    elif args.remove_schedule:
        print(remove_schedule())
    else:
        try:
            print(log(update()))
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
            print(log(f"Failed: {error}"))
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
