# Sitrep: every section is a numbered list of points, with lettered sub-lists

Every sitrep section, Goal and Status included, is now a numbered list of points, one statement
each (`configs/claude/skills/engineering-team/references/status-updates.md` §3.2). A point that
lists several things puts them in a lettered sub-list (a, b, c). A section with one point and no
sub-list stays a plain line.

- **Why:** the user read a real sitrep whose Goal ran ten pieces of feedback into one sentence and
  whose Status was a paragraph. They asked for the goal's parts as a lettered sub-list, the same
  for Status, and for the rule to cover every section and every sub-list.
- **Markdown form:** a sub-list is written as a nested numbered list. Claude Code's terminal is
  expected to draw the second level as a, b, c. That expectation was not confirmed from the
  binary, so the first sitrep after this change was the check. Typed letters (`a.`) are not used,
  because markdown joins such lines into one.
- The worked example, the Status, Goal and Needs-from-you rules, `team-structure.md`'s output rule
  and the rule-ownership row follow.
