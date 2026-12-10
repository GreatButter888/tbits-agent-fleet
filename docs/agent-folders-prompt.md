# Prompt: build the Tbits Agent Folders project

Paste everything below the line into a new agent session (Claude Code or Goose),
opened in an empty folder for the new project.

---

Build **Tbits Agent Folders**: a small Git repo that syncs a tree of agent folders
(each with an `AGENTS.md` context file) to every team member's machine, into a folder
each person chooses. It works with **Claude Code** and **Goose**. It is the companion to
an existing project, **Tbits Skill Fleet**, which syncs skills. Copy its patterns, but
keep the two projects fully independent.

## Reference implementation

Tbits Skill Fleet is at https://github.com/GreatButter888/tbits-agent-fleet (public). Read its
`sync.py`, `verify.py`, `update.py`, `test_sync.py` and `.github/workflows/validate.yml`
before writing code. Match their style: Python 3.9+, standard library only, a dry run by
default, `--install` to apply, `--home` so tests run against a temp folder, and anything
replaced gets moved to a timestamped backup folder, never deleted.

## Boundaries: never touch what Skill Fleet owns

Do not create, replace or remove any of these: `~/.claude/skills/*`, `~/.claude/CLAUDE.md`,
`~/.config/goose/.goosehints`, `~/.agent-fleet/backups/`, `~/.agent-fleet/update.log`, or
the launchd job `com.tbits.agent-fleet-update`.

Use your own state folder, `~/.agent-folders/` (`config.json`, `backups/`, `update.log`), and
your own launchd label, `com.tbits.agent-folders-update`.

## What to build

### 1. Repo layout

```
agents/                 the synced folder tree (content)
  AGENTS.md             workspace-wide context
  CLAUDE.md -> AGENTS.md
  afl/                  test content (spec below)
goose/recipes/          Goose recipes (spec below)
sync.py  verify.py  update.py  test_sync.py
.github/workflows/validate.yml
README.md
```

### 2. `sync.py`: the person chooses the folder

- The first `--install` asks: `Where should agent folders go? [~/tbits-agents]`. A
  `--agents-dir PATH` flag sets it without asking. Save the choice to
  `~/.agent-folders/config.json` as `{"agents_dir": "..."}`. Later runs and `update.py`
  reuse it. Non-interactive runs with no saved choice use the default.
- If `~/.agent-folders/config.json` is missing but `~/.agent-fleet/config.json` has an
  `agents_dir` (left over from a prototype), offer that as the default answer.
- Link each **top-level entry** of `agents/` into the chosen folder (`<dir>/afl ->
  <repo>/agents/afl`, `<dir>/AGENTS.md`, `<dir>/CLAUDE.md`). Do not link the whole folder
  as one symlink. The chosen folder is a real folder the person owns, and anything they
  create at its top level stays local (never in the repo, never synced).
- Changing the folder (`--agents-dir` with a new path) moves the links: create them in the
  new folder, and remove the repo-pointing links from the old one. Leave the person's own
  folders alone.
- Remove stale links: any link in the chosen folder that points into this repo but whose
  source no longer exists.
- If the chosen path is itself a symlink into this repo (an older layout), move it to the
  backup folder and make a real folder in its place.
- Goose recipes: link **each recipe file** into `~/.config/goose/recipes/<file>`, creating
  that folder if needed and only if `~/.config/goose/` exists. Don't link the folder
  itself, because other projects may add recipes there too.

### 3. `verify.py`

- Every folder under `agents/` that has an `AGENTS.md` must have a `CLAUDE.md` that is a
  **symlink to `AGENTS.md`** (relative link target, exactly `AGENTS.md`). Fail with a fix
  hint: `cd there; ln -s AGENTS.md CLAUDE.md`.
- Relative Markdown links in every `AGENTS.md` must resolve.
- If the `goose` command is available, run `goose recipe validate` on each recipe. If it
  isn't (for example in CI), skip that check and say so.

### 4. `update.py`

Same behaviour as Skill Fleet's: skip unless there's an `origin` remote, the checkout is on
`main`, the tree is clean, and the pull can fast-forward. After pulling, run `verify.py` and
roll back to the previous commit if it fails. Then run `sync.py --install`.
`--install-schedule` / `--remove-schedule` manage a launchd job (every 30 min) on macOS and
print a crontab line elsewhere.

### 5. Goose recipes (`goose/recipes/`)

- `fleet-setup.yaml`, "Agent folders setup". A required `agents_dir` parameter. It finds
  the repo (via the recipe symlink's target, or asks), dry-runs
  `sync.py --agents-dir "<dir>"`, summarises the changes in plain words, stops and asks if
  anything would be replaced, and otherwise installs.
- `new-agent-folder.yaml`, "New agent folder". Parameters `path` (relative to the agents
  folder) and `purpose`. It reads `agents_dir` from `~/.agent-folders/config.json`, refuses
  to overwrite, and creates `AGENTS.md` (a `# <Name> agent` heading, the purpose, and a short
  `## Context` list) plus `CLAUDE.md` as a symlink. Then it tells the person whether the
  folder will sync: a top-level folder stays local, and a folder inside a synced folder
  (like `afl/...`) lives in the repo and only syncs after commit and push.

Run `goose recipe validate` on both.

### 6. Test content (dummy data, no real club information)

- `agents/AGENTS.md`: workspace root. Includes the line: If the user says "workspace check",
  reply: "tbits workspace root loaded."
- `agents/afl/AGENTS.md`: league layer. Includes: If the user says "workspace check", also
  reply: "AFL league layer loaded."
- One folder per club, `agents/afl/<slug>/AGENTS.md`, listing Club, Nickname and Test code,
  then a `## Confirmation line` section reading `<Club> agent is working
  (tbits-agent-folders, AFL-<CODE>-01)`, plus: If the user says "workspace check", also reply
  with the confirmation line.
- Every folder gets its `CLAUDE.md -> AGENTS.md` symlink.

| slug | Club | Nickname | Code |
| --- | --- | --- | --- |
| adelaide-crows | Adelaide Crows | Crows | ADE |
| brisbane-lions | Brisbane Lions | Lions | BRL |
| carlton | Carlton | Blues | CAR |
| collingwood | Collingwood | Magpies | COL |
| essendon | Essendon | Bombers | ESS |
| fremantle | Fremantle | Dockers | FRE |
| geelong-cats | Geelong Cats | Cats | GEE |
| gold-coast-suns | Gold Coast Suns | Suns | GCS |
| gws-giants | GWS Giants | Giants | GWS |
| hawthorn | Hawthorn | Hawks | HAW |
| melbourne | Melbourne | Demons | MEL |
| north-melbourne | North Melbourne | Kangaroos | NME |
| port-adelaide | Port Adelaide | Power | POR |
| richmond | Richmond | Tigers | RIC |
| st-kilda | St Kilda | Saints | STK |
| sydney-swans | Sydney Swans | Swans | SYD |
| west-coast-eagles | West Coast Eagles | Eagles | WCE |
| western-bulldogs | Western Bulldogs | Bulldogs | WBD |

## Already verified (Dec 2026, Claude Code + Goose 1.56)

- **Claude Code reads `CLAUDE.md`, not `AGENTS.md`.** A `CLAUDE.md` that is a symlink to
  `AGENTS.md` makes both tools load the folder's context **and every parent folder's**. A
  `CLAUDE.md` containing only an `@AGENTS.md` import loaded just the current folder's file,
  with no parent layers, so don't use imports.
- Goose reads `AGENTS.md` natively and loads parent layers with no extra settings.
- Context layering works with the per-entry link layout. In the chosen folder, a person's
  own top-level folder inherited the workspace root context but not the AFL layer, which is
  correct.
- Goose's recipe library is `~/.config/goose/recipes/`. `goose recipe list` shows linked
  recipes, and `goose run --no-session --recipe <name> --params k=v` runs one
  non-interactively.
- `~/.local/share/goose/projects.json` is Goose's own recently-used-folders list, which it
  rewrites itself. Don't sync into it.
- On the author's Mac, `~/tbits-agents` exists and is empty, ready for this project.
- GitHub's `ubuntu-latest` runner has no Python 3.9. In CI, use the runner's `python3`
  without `actions/setup-python`.

## Tests (unittest, temp home only, never the real home)

Cover: first install fills the chosen folder and a second plan is empty. The person's own
folders survive. Changing the folder moves the links and cleans the old folder. The old
whole-folder symlink is migrated. Stale links are removed. Recipe files are linked one by
one, only when Goose is set up. The CLI saves the choice. `verify.py` passes on the repo.

## Acceptance (do these on the real machine, then report the results)

1. `python3 verify.py && python3 -m unittest` passes.
2. A dry run, then `python3 sync.py --install --agents-dir ~/tbits-agents`. A second dry run
   shows no changes.
3. In `~/tbits-agents/afl/sydney-swans`, ask each tool this:
   `Without reading any files or running tools, answer from your loaded context only. For
   each phrase, say YES if it appears in your context files or NO if not: (1) "tbits
   workspace root loaded" (2) "AFL league layer loaded" (3) "AFL-SYD-01". Reply as three
   lines like "1 YES".`
   Use `claude -p "<prompt>"` and `goose run --no-session -t "<prompt>"`. Both must answer
   YES to all three.
4. `goose recipe list` shows both recipes. Run "New agent folder" to create a top-level test
   folder, confirm it loads the root layer and isn't in `git status`, then delete it.
5. Confirm that nothing Skill Fleet owns changed: `ls -la ~/.claude/skills ~/.claude/CLAUDE.md
   ~/.config/goose/.goosehints`.

## Git and GitHub

Commit locally with clear messages. Don't create the GitHub repo or push until the person
confirms. The intended remote is a **private** repo, `tbits-agent-folders`, because real
agent folders will hold client and team context. Before any push, check that no real client
data is in the tree.

## README

Write it for a non-developer teammate: what it is, the one-command setup (including the
folder question), how layering works, the "Created in → Syncs?" table (top level = local;
inside a synced folder = shared after push), adding a folder (the recipe, or by hand with
the `ln -s` step), the update schedule, backups and undo.
