#!/usr/bin/env python3
"""Skill fleet: link this repo's skills and global instructions into each AI tool.

  Claude Code  skills/<name>    -> ~/.claude/skills/<name>
               instructions.md  -> ~/.claude/CLAUDE.md
  Goose        reads ~/.claude/skills itself (Skills extension)
               instructions.md  -> ~/.config/goose/.goosehints
               (only when ~/.config/goose exists, i.e. Goose is set up)

Owns only those paths. Other entries in ~/.claude/skills (yours, or Claude's
own synced/ folder) are never touched. Agent folders live in a separate project.

Dry run by default: prints what would change and exits 1 if anything would.
Pass --install to apply. Anything replaced is moved to
~/.agent-fleet/backups/<timestamp>/ first, never deleted.

Works on Python 3.9+ with no third-party packages.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
SKILLS = ROOT / "skills"
INSTRUCTIONS = ROOT / "instructions.md"


def points_into_repo(link: Path) -> bool:
    target = Path(os.readlink(link))
    if not target.is_absolute():
        target = link.parent / target
    return target == ROOT or ROOT in target.parents


def planned_links(home: Path) -> list[tuple[Path, Path]]:
    """(link location, repo source) pairs this fleet owns."""
    pairs = []
    for folder in sorted(SKILLS.iterdir()):
        if (folder / "SKILL.md").is_file():
            pairs.append((home / ".claude/skills" / folder.name, folder))
    if INSTRUCTIONS.is_file():
        pairs.append((home / ".claude/CLAUDE.md", INSTRUCTIONS))
        if (home / ".config/goose").is_dir():
            pairs.append((home / ".config/goose/.goosehints", INSTRUCTIONS))
    return pairs


def stale_links(home: Path, wanted: set[Path]) -> list[Path]:
    """Skill links that point into this repo but whose skill was removed."""
    root = home / ".claude/skills"
    if not root.is_dir():
        return []
    return [entry for entry in sorted(root.iterdir())
            if entry.is_symlink() and entry not in wanted and points_into_repo(entry)]


def plan(home: Path) -> list[dict]:
    changes = []
    pairs = planned_links(home)
    for link, source in pairs:
        if link.is_symlink() and Path(os.readlink(link)) == source:
            continue
        action = "replace" if (link.exists() or link.is_symlink()) else "create"
        changes.append({"action": action, "path": str(link), "source": str(source)})
    for link in stale_links(home, {link for link, _ in pairs}):
        changes.append({"action": "remove", "path": str(link)})
    return changes


def apply(home: Path, changes: list[dict]) -> Path | None:
    if not changes:
        return None
    backup = home / ".agent-fleet/backups" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    for change in changes:
        path = Path(change["path"])
        if change["action"] in ("replace", "remove"):
            saved = backup / path.relative_to(home)
            saved.parent.mkdir(parents=True, exist_ok=True)
            path.rename(saved)
        if change["action"] in ("create", "replace"):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.symlink_to(change["source"])
    return backup


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--install", action="store_true", help="apply the changes")
    parser.add_argument("--home", default=str(Path.home()), help="target home (use a temp dir to test)")
    args = parser.parse_args(argv)

    home = Path(args.home).expanduser().resolve()
    changes = plan(home)
    result = {"home": str(home), "changes": changes}
    if args.install:
        backup = apply(home, changes)
        result["backup"] = str(backup) if backup else None
        result["remaining"] = plan(home)
        print(json.dumps(result, indent=2))
        return 1 if result["remaining"] else 0
    print(json.dumps(result, indent=2))
    return 1 if changes else 0


if __name__ == "__main__":
    sys.exit(main())
