<img src="assets/icon.svg" width="64" height="64" alt="">

# Tbits Skill Fleet

One place for your team's AI skills and global instructions, shared by Claude Code and Goose. Every machine that clones this repo gets the same skills, and edits pushed to GitHub reach every machine automatically.

Agent folders (per-client or per-team `AGENTS.md` context) live in a separate project. See [docs/agent-folders-prompt.md](docs/agent-folders-prompt.md).

## How it works

```
 you edit a skill ──► git push ──► GitHub (main)
                                     │
            every 30 min, each machine runs update.py:
            git pull ─► verify.py ─► sync.py --install
                                     │
   ~/.claude/skills/<skill>    ──symlink──►  <this repo>/skills/<skill>
   ~/.claude/CLAUDE.md         ──symlink──►  <this repo>/instructions.md
   ~/.config/goose/.goosehints ──symlink──►  <this repo>/instructions.md
```

Instead of copying files, `sync.py` puts **symlinks** that point back into this repo, so the repo is the only real copy. A `git pull` changes what the tools see straight away. New skills only need one `sync.py --install` (which `update.py` runs for you).

## Supported tools

| Tool | Skills | Global instructions |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/<name>` (linked by `sync.py`) | `~/.claude/CLAUDE.md` |
| Goose | Reads `~/.claude/skills/` itself; needs the **Skills** extension (on by default) | `~/.config/goose/.goosehints`, linked only if `~/.config/goose/` exists |

Entries in `~/.claude/skills/` that this repo doesn't own, such as your own skills or Claude's `synced/` folder, are never touched.

## Layout

| Path | What it is |
| --- | --- |
| `skills/<name>/SKILL.md` | One folder per skill. `name:` in the frontmatter must match the folder name. |
| `instructions.md` | Global instructions for every Claude Code and Goose session. Keep it short and tool-neutral. |
| `sync.py` | Creates the symlinks. Dry run by default; `--install` applies. |
| `verify.py` | Checks frontmatter and relative links in every skill. |
| `update.py` | Pulls from GitHub and relinks. `--install-schedule` runs it every 30 min. |
| `test_sync.py` | Tests the installer against a throwaway home folder. |
| `.github/workflows/validate.yml` | Runs `verify.py` and the tests on every push. |

## Set up a machine

Needs Git and Python 3.9+ (macOS ships with both).

```sh
git clone https://github.com/GreatButter888/tbits-agent-fleet.git ~/tbits-skill-fleet
cd ~/tbits-skill-fleet
python3 sync.py                       # dry run: shows what it would change
python3 sync.py --install             # apply (replaced items go to ~/.agent-fleet/backups/)
python3 update.py --install-schedule  # optional: auto-update every 30 min
```

Check the dry run first. If it says `"replace"` for `~/.claude/CLAUDE.md` or `~/.config/goose/.goosehints`, that machine already has its own instructions file; installing moves it to the backup folder.

Keep the clone where it is. The symlinks point at that path. If you move it, run `python3 sync.py --install` again from the new location.

## Add or change a skill

```sh
mkdir skills/my-skill && $EDITOR skills/my-skill/SKILL.md
python3 verify.py && python3 -m unittest
python3 sync.py --install             # links it on this machine
git add -A && git commit -m "Add my-skill" && git push
```

Other machines pick it up on their next scheduled update, or run `python3 update.py` to update now. To remove a skill, delete its folder and push; the next sync removes the link everywhere.

Test: say **fleet test** in Claude Code or Goose. The two placeholder skills reply "fleet-test-… exists (loaded from tbits-agent-fleet)". Delete `skills/fleet-test-*` once real skills are in.

## Safety rules

- `update.py` only fast-forwards a clean `main` checkout. With uncommitted edits or local commits it skips and logs why.
- If pulled skills fail `verify.py`, it rolls back to the previous commit.
- Nothing is deleted. Anything `sync.py` replaces is moved to `~/.agent-fleet/backups/<timestamp>/`.
- Logs: `~/.agent-fleet/update.log`.
- This repo is **public**. No secrets, tokens, client names or internal processes in skills or instructions.

## Undo

```sh
python3 update.py --remove-schedule
rm ~/.claude/skills/<name>            # removes only the symlink
cp -R ~/.agent-fleet/backups/<timestamp>/.claude/skills/<name> ~/.claude/skills/
```
