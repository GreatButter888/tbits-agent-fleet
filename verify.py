#!/usr/bin/env python3
"""Check every skill before it ships: frontmatter, folder name, relative links."""
from __future__ import annotations

from pathlib import Path
import re
import sys
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent
SKILLS = ROOT / "skills"
LINK = re.compile(r"(?<!!)\[[^\]\n]+\]\(([^)\s]+)\)")


def check() -> list[str]:
    errors = []
    folders = [f for f in sorted(SKILLS.iterdir()) if f.is_dir()]
    if not folders:
        errors.append("skills/ has no skill folders")
    for folder in folders:
        skill = folder / "SKILL.md"
        rel = skill.relative_to(ROOT)
        if not skill.is_file():
            errors.append(f"{folder.relative_to(ROOT)}: missing SKILL.md")
            continue
        parts = skill.read_text(encoding="utf-8").split("---", 2)
        if len(parts) < 3 or parts[0].strip():
            errors.append(f"{rel}: must start with --- frontmatter ---")
            continue
        name = re.search(r"^name:\s*['\"]?([^'\"\n]+?)['\"]?\s*$", parts[1], re.M)
        if not name:
            errors.append(f"{rel}: frontmatter needs name:")
        elif name.group(1) != folder.name:
            errors.append(f"{rel}: name '{name.group(1)}' must match folder '{folder.name}'")
        if not re.search(r"^description:\s*\S", parts[1], re.M):
            errors.append(f"{rel}: frontmatter needs description:")

    for doc in list(SKILLS.rglob("*.md")) + [ROOT / "instructions.md"]:
        if not doc.is_file():
            continue
        for target in LINK.findall(doc.read_text(encoding="utf-8")):
            target = target.split("#", 1)[0]
            if not target or re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith(("/", "~")):
                continue
            if not (doc.parent / unquote(target)).exists():
                errors.append(f"{doc.relative_to(ROOT)}: broken link {target}")
    return errors


def main() -> int:
    errors = check()
    for error in errors:
        print(f"ERROR {error}")
    count = sum(1 for f in SKILLS.iterdir() if (f / "SKILL.md").is_file())
    print(f"{count} skills checked, {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
