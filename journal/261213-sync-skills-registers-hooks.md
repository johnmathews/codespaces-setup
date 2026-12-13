# /sync-skills registers hooks

> Purpose
>
> Why `/sync-skills` now registers hook assets in `~/.claude/settings.json`,
> and the contract a hook asset has to meet.

## 1. Why

The Fable hook ([261213-opus-and-sonnet-only.md](261213-opus-and-sonnet-only.md))
reached the main machine through `/sync-skills`, but a hook file in
`~/.claude/hooks/` does nothing until `settings.json` names it. A Codespace
registers it in `17-claude-skills.sh`, which the main machine does not run while
`~/.claude` may hold unsynced edits. So the main machine needed a manual
`--install`. The user asked that things just work, with as few steps as possible
(2026-12-13).

## 2. Decisions

- **The sync registers every `hooks/*` asset** at the end of each sync that is
  not a dry run, a conflict or a failure: the in-sync, pull-only and push
  paths. An already-synced machine is covered too, because "in sync" also
  registers.
- **Each hook registers itself.** The contract: an executable that takes
  `--install SETTINGS` and is idempotent. The sync knows no hook's settings
  entry, so adding a hook needs no change to the sync's code.
- **A failed registration is a `note:` line, not a failed sync.** The files are
  already synced by then. A `settings.json` that will not parse is left as it
  is, for the user to fix.
- **A dry run registers nothing**, and the report gains a `Hooks:` line.
- The push path's checks now include `block-fable.py --selftest`, now that
  hooks are an asset.
