---
name: issues
description: File, update or comment on an issue or ticket, on GitHub or Linear, in a fixed shape — the project's tracker, team and labels read from its CLAUDE.md, a duplicate check first, a title in the tracker's convention, a TL;DR-first body with labelled evidence, checks before and after filing, and progress comments as the work moves. Use whenever the user asks to file, create, raise, open or log an issue, ticket, bug or follow-up, in any words ("make a Linear ticket for this", "raise a bug", "open an issue", "add a follow-up to the board", "update the ticket", "comment on HOR-12"), and whenever work in hand is tracked by an issue that should hear about its progress.
---

# Issues

File and update issues the same way every time, on GitHub or Linear, whether the user asks for one or
another skill or command (the engineering-team skill, `/done`, `/prompt`) files it.

## Step 1 — Load the rules

Read `references/issues.md` in this skill (deployed at `~/.claude/skills/issues/references/issues.md`).
It owns every rule: when to file and when not to (§1, §2), the labels (§3, §4), the title (§5), the body
(§6), updates (§7), the steps for GitHub (§8) and Linear (§9), and tracking issues with their milestone
updates (§10). This file restates none of them, so the two cannot drift.

## Step 2 — Read the project's settings

Read the `## Issues` section of the project's `CLAUDE.md` (§1 of the rules): the tracker, the team, the
project, the labels every issue carries, the title convention, how to write links, and any other project
rule there. A project's own line wins over a general default. With no section, follow §1's fallback.

## Step 3 — File or update

Follow §8 (GitHub) or §9 (Linear) step by step, including the duplicate search first and the check of
what landed after. Run the checks with this skill's script:

```bash
L=~/.claude/skills/issues/scripts/issue_labels.py
```

Before filing more than three issues in one go, show the count and the titles and wait for a yes (§2).

## Step 4 — Report

Give the user each issue's identifier and link, and say what was checked. Name anything left out, such
as a label that does not exist on the tracker, and ask about it rather than inventing one.
