<img src="assets/icon.svg" width="64" height="64" alt="">

# Tbits Agent Fleet

One place for your AI skills and global instructions, shared by Claude Code and Goose. Every machine that clones this repo gets the same skills, and edits pushed to GitHub reach every machine automatically.

## How it works

```
 you edit a skill ──► git push ──► GitHub (main)
                                     │
            every 30 min, each machine runs update.py:
            git pull ─► verify.py ─► sync.py --install
                                     │
   ~/.claude/skills/<skill>  ──symlink──►  <this repo>/skills/<skill>
   ~/.claude/CLAUDE.md       ──symlink──►  <this repo>/instructions.md
   ~/.config/goose/.goosehints ─symlink──►  <this repo>/instructions.md
```

Claude Code reads skills from `~/.claude/skills/`. Instead of copying files there, `sync.py` puts **symlinks** that point back into this repo, so the repo is the only real copy. A `git pull` changes what Claude sees straight away. New skills only need one `sync.py --install` (which `update.py` runs for you).

## Supported tools

| Tool | Skills | Global instructions |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/<name>` (linked by `sync.py`) | `~/.claude/CLAUDE.md` |
| Goose | Reads `~/.claude/skills/` itself; needs the **Skills** extension enabled | `~/.config/goose/.goosehints`, linked only if `~/.config/goose/` exists |

To add another tool later, add its paths to `planned_links()` in `sync.py`.

Folders in `~/.claude/skills/` that this repo doesn't own, such as `synced/`, are never touched.

## Layout

| Path | What it is |
| --- | --- |
| `skills/<name>/SKILL.md` | One folder per skill. `name:` in the frontmatter must match the folder name. |
| `instructions.md` | Global instructions for every Claude Code and Goose session. Keep it tool-neutral. |
| `sync.py` | Creates the symlinks. Dry run by default; `--install` applies. |
| `verify.py` | Checks frontmatter and relative links in every skill. |
| `update.py` | Pulls from GitHub and relinks. `--install-schedule` runs it every 30 min. |
| `test_sync.py` | Tests the installer against a throwaway home folder. |
| `.github/workflows/validate.yml` | Runs `verify.py` and the tests on every push. |

## Set up a machine

Needs Git and Python 3.9+ (macOS ships with both).

```sh
git clone https://github.com/<ORG>/tbits-agent-fleet.git ~/tbits-agent-fleet
cd ~/tbits-agent-fleet
python3 sync.py                     # dry run: shows what it would change
python3 sync.py --install           # apply (replaced items go to ~/.agent-fleet/backups/)
python3 update.py --install-schedule  # optional: auto-update every 30 min
```

Keep the clone where it is. The symlinks point at that path, so moving or deleting the folder breaks them. If you do move it, run `python3 sync.py --install` again from the new location.

## Add or change a skill

```sh
mkdir skills/my-skill && $EDITOR skills/my-skill/SKILL.md
python3 verify.py && python3 -m unittest
python3 sync.py --install           # links it on this machine
git add -A && git commit -m "Add my-skill" && git push
```

Other machines pick it up on their next scheduled update, or run `python3 update.py` to update now.

To remove a skill, delete its folder and push. The next sync removes the dangling link.

## Safety rules

- `update.py` only fast-forwards a clean `main` checkout. If you have uncommitted edits or local commits, it skips and logs why.
- If pulled skills fail `verify.py`, it rolls back to the previous commit.
- Nothing is deleted. Anything `sync.py` replaces is moved to `~/.agent-fleet/backups/<timestamp>/`.
- Logs are in `~/.agent-fleet/update.log`.
- Don't put secrets, tokens or client data in skills. Everything here gets pushed to GitHub.

## Undo

```sh
python3 update.py --remove-schedule
rm ~/.claude/skills/<name>            # removes only the symlink
cp -R ~/.agent-fleet/backups/<timestamp>/.claude/skills/<name> ~/.claude/skills/
```

## Ideas for later

Based on a larger reference fleet, add these only when you need them:

- Other AI tools (Codex, Gemini): link the same `skills/` into their folders. Many also read `~/.agents/skills/`.
- Shared MCP server config.
- Subagent definitions in `claude/agents/` linked to `~/.claude/agents/`.
- Source manifests for skills borrowed from other repos (e.g. `antislop` comes from `drunkrhin0/antislop`).
