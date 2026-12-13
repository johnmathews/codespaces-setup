# /sync-skills is now /sync-claude

> Purpose
>
> Why the sync command was renamed, why to that name, and how a machine moves
> from the old name to the new one.

## 1. Why

Since [261213-sync-skills-registers-hooks.md](261213-sync-skills-registers-hooks.md)
the sync covers hooks as well as skills, commands and its own script, so
"skills" undersold it. The user asked to rename it (2026-12-13).

## 2. Decisions

- **`sync-claude`, not `sync-setup`.** It keeps `~/.claude` and
  `configs/claude/` equal and nothing else. In this repo "setup" means
  `setup.sh` and the whole Codespace (dotfiles, zsh, Neovim, tools), which the
  sync does not touch.
- **Everything moves to the new name:** the command, the script, the test
  folder (`tests/sync-claude/`), the base ref (`refs/sync-claude/base`), the
  state folder (`~/.local/state/sync-claude/`), the branch prefix, the PR
  trailer and the `SYNC_CLAUDE_*` variables. Journal entries keep the old name,
  because they record what happened at the time.
- **No forwarding stub.** The plan was to keep a `sync-skills.sh` that hands
  off to the new script. The old script checks every asset it lists against
  `17-claude-skills.sh` on `origin/main` and stops before changing anything
  when one is missing, so it could never pull a stub once the old name left the
  repo. Instead:
  - **The new script migrates a machine on its first run.** It reads
    `refs/sync-skills/base` when its own ref is missing and moves it (not in a
    dry run), and after the first real sync it removes the old command and
    script from `~/.claude`, keeping a copy in the backups folder.
  - **The main machine starts the new script once by hand**, from the repo
    checkout, after the merge.
  - **`17-claude-skills.sh` removes the old files from a Codespace** on its
    next `setup.sh` run.
- **A Codespace that runs the old `/sync-skills` before re-running setup**
  stops at that preflight check with nothing changed. `bash setup.sh --group
  claude` fixes it.
