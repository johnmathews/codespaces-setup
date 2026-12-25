---
name: linear-chart
description: Draw a text pacing chart of one person's issues in the current Linear cycle — solid blocks for issues done by each working day, diagonal lines for the gap to that day's target, a done/target column, and an ahead/behind line. Use when the user types /linear-chart, or asks how they are pacing in the cycle, for their burn-up or burndown, or for "my cycle chart" ("am I on track this cycle", "how many have I closed this cycle", "show my pace").
---

# Linear chart

Linear draws a cycle chart only for a whole team; it cannot be filtered to one person. This skill
draws that person's chart as text, from Linear's own data.

Arguments, all optional, in any order: a team key or name (default: the team the project's
`CLAUDE.md` names under Issues, else ask), a person (default `me`), `points` to weigh by estimate
instead of counting issues, and `cycle=previous` or `cycle=next` (default the current cycle).

## 1. Fetch

1. `list_cycles` with the team and `type: current` (or the cycle asked for). Keep `id`, `number`,
   `startsAt`, `endsAt`.
2. `list_issues` with `team`, `cycle: <id>`, `assignee: <person>`, `includeArchived: true`,
   `limit: 250`, and `fields: ["id","title","statusType","completedAt","estimate"]`. Follow the
   cursor while `hasNextPage` is true.

## 2. Draw

Pass the data to the script on stdin through a heredoc. Write no file. Copy the values exactly as
Linear returned them:

```bash
python3 -I ~/.claude/skills/linear-chart/scripts/cycle_pace.py [--points] <<'EOF'
{"team":"HOR","cycle":{"number":3,"startsAt":"…","endsAt":"…"},
 "issues":[{"id":"HOR-147","statusType":"completed","completedAt":"…","estimate":null}, …]}
EOF
```

If `~/.claude/skills` does not resolve, use the directory this file is in. `--tz` defaults to
`Europe/Amsterdam`. It decides which day an issue closed on. `--today YYYY-MM-DD` is only for examples.

What the script does, so you can explain it:

- Rows are working days. Weekends are skipped, and the target stays flat over them, as in Linear.
- Scope is the person's issues in the cycle now. Canceled and duplicate issues are left out. Issues
  closed before the cycle began count as done from day one.
- The target at the end of working day *n* of *N* is scope × *n* / *N*, rounded.
- A past or current day shows `█` per issue done by the end of that day, then `╱` for any shortfall
  against that day's target. A future day shows only `╱` up to its target, with `–` as done.
- Bars scale down past 40 blocks, and the header says the scale.

## 3. Reply

Put the script's output in a code block, unchanged. Under it, at most three bullets:

- When it is a weekend or the cycle has ended, say so.
- When nothing in the cycle has an estimate, and only then, mention that issues are counted, not
  points.
- Scope uses today's issue list for every day. Linear does not say when each issue joined the cycle.
  Mention this only when an issue was created after the cycle started.

Change nothing in Linear.
