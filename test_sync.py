"""Run with: python3 -m unittest -v"""
import os
from pathlib import Path
import tempfile
import unittest

import sync
import verify


class SyncTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_install_links_every_skill_and_is_idempotent(self):
        self.assertTrue(sync.plan(self.home))
        sync.apply(self.home, sync.plan(self.home))
        self.assertEqual(sync.plan(self.home), [])
        for folder in sync.SKILLS.iterdir():
            if (folder / "SKILL.md").is_file():
                self.assertTrue((self.home / ".claude/skills" / folder.name / "SKILL.md").is_file())

    def test_existing_skill_is_backed_up_not_deleted(self):
        name = next(f.name for f in sync.SKILLS.iterdir() if (f / "SKILL.md").is_file())
        old = self.home / ".claude/skills" / name
        old.mkdir(parents=True)
        (old / "SKILL.md").write_text("old copy")
        backup = sync.apply(self.home, sync.plan(self.home))
        self.assertEqual((backup / ".claude/skills" / name / "SKILL.md").read_text(), "old copy")
        self.assertTrue(old.is_symlink())

    def test_unrelated_skills_are_left_alone(self):
        mine = self.home / ".claude/skills/synced"
        mine.mkdir(parents=True)
        sync.apply(self.home, sync.plan(self.home))
        self.assertTrue(mine.is_dir() and not mine.is_symlink())

    def test_removed_skill_link_is_cleaned_up(self):
        stale = self.home / ".claude/skills/gone"
        stale.parent.mkdir(parents=True)
        stale.symlink_to(sync.SKILLS / "gone")
        actions = {c["path"]: c["action"] for c in sync.plan(self.home)}
        self.assertEqual(actions[str(stale)], "remove")
        sync.apply(self.home, sync.plan(self.home))
        self.assertFalse(os.path.lexists(stale))


    def test_goose_hints_only_when_goose_is_set_up(self):
        hints = self.home / ".config/goose/.goosehints"
        sync.apply(self.home, sync.plan(self.home))
        self.assertFalse(os.path.lexists(hints))
        (self.home / ".config/goose").mkdir(parents=True)
        sync.apply(self.home, sync.plan(self.home))
        self.assertEqual(Path(os.readlink(hints)), sync.INSTRUCTIONS)
        self.assertEqual(Path(os.readlink(self.home / ".claude/CLAUDE.md")), sync.INSTRUCTIONS)


class VerifyTest(unittest.TestCase):
    def test_repo_skills_pass(self):
        self.assertEqual(verify.check(), [])


if __name__ == "__main__":
    unittest.main()
