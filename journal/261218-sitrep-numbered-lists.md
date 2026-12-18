# Sitrep sections are numbered lists

Every sitrep section with more than one item is now a numbered list, starting at 1 in each
section (`configs/claude/skills/engineering-team/references/status-updates.md` §3.2). A section
with one item is a plain line after its heading. Nested items, such as the optional follow-ups,
are numbered too.

- **Why:** the user asked for it, so any line can be referred to as "Need to do 3". Before, the
  progress sections were bullets and only the asks were numbered.
- `team-structure.md` §"Output Formatting Rule" had a sitrep exception ("the user asked for
  bullets there"). It now says the sitrep follows the numbered-list rule. The rule-ownership row
  that pointed at "the bullets exception" was renamed to match.
- The worked example in §3 uses the new format. Its single ask is now a plain line, and its
  optional follow-ups gained a second item so the nested numbering shows.
