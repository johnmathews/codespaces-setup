# Filing issues becomes its own skill

> Purpose
>
> Why the issue-filing rules moved out of the engineering-team skill into an `issues` skill, what moved, and the general rules added on the way.

## 1. Why

The user keeps per-project Linear guidance (team, a label every issue carries, a title prefix, full GitHub URLs, ask before bulk-creating, comment on progress) in a project's `CLAUDE.md` and memory, and wanted it in a skill that syncs between clients. Nearly all the general rules already existed in engineering-team's `references/issues.md`, but only engineering-team, `/done` and `/prompt` ever loaded that file. A plain "make a Linear ticket" loaded nothing.

## 2. Decisions (the user's, 2026-12-02)

- **Its own skill, not folded into another.** `skills/issues/` owns `references/issues.md` and `scripts/issue_labels.py`; engineering-team, `/done` and `/prompt` point at it by deployed path.
- **Project facts stay in the project.** Team, label values and title prefixes belong in each project's `## Issues` section, not in the synced skill.

## 3. What changed

1. Moved: `references/issues.md` and `scripts/issue_labels.py` to `configs/claude/skills/issues/`; `tests/engineering-team-issue-labels/` to `tests/issue-labels/`. The script finds its table at the same relative path, so its code did not change.
2. New `skills/issues/SKILL.md`: triggers on any request to file, update or comment on an issue or ticket, and points at the rules without restating them.
3. `issues.md` gained:
   - §1 item 4: a user's own request is a reason to file.
   - §1 settings `Labels:` (labels every issue carries) and `Links:`, and "any other line is a project rule too".
   - §2: ask before filing more than three issues at once.
   - §3: the project's own labels join the scheme.
   - §9.3: never a bare `#<n>` on Linear, and brackets in link text go in a code span.
   - §10.3: milestone comments go on any issue covering the work, not only a tracking issue.
   - The footer and §7 item 6 cover an issue filed at the user's request.
4. Wiring: `17-claude-skills.sh` deploys the skill, `sync-skills.sh` lists it in `ASSETS` and runs its selftest, `ci.yml` and the sync test use the new paths.
5. Checks: the command-link check now resolves any `~/.claude/skills/<name>/...` path in a command or skill doc against that vendored skill. The drift-scan adds the `issues` skill's docs to its corpus under their deployed path, so the rule-ownership index can keep mapping those rules.

## 4. Next

- Run `/sync-skills` on each machine to pull the move into `~/.claude`. The first run pulls the new `sync-skills.sh`, which restarts and then pulls `skills/issues`.
- Projects on Linear can add `Labels:` and `Links:` lines to their `## Issues` section.
