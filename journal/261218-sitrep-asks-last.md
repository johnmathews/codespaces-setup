# Sitrep: "Needs from you" last, "Heads-up" before it

The sitrep shape (`configs/claude/skills/engineering-team/references/status-updates.md` §3)
now runs: Goal, Status, Done, Doing, Need to do, Session, Heads-up, Needs from you.
"Needs from you" used to sit third, under Status.

- **Why:** the user asked for it. A reply is read from the bottom of the terminal up, so the
  one section that needs action is where the eye stops.
- **Session verdict:** the closing rule said the verdict "can this session be closed" is the
  last line of the final summary, which would contradict "Needs from you is always last". The
  verdict now ends the Session section instead (`SKILL.md` §"Closing a run",
  `phase-4-wrap-up.md`, `status-updates.md` §2.2), so anything blocking the close is still the
  last thing on screen when it is an ask.
- §3.1's per-section rules, the worked example, the rule-ownership index row and the `sitrep`
  skill's description follow the new order.
- Not changed: when a sitrep triggers a hand-over, `/prompt`'s Step 5 report still follows the
  sitrep (the `sitrep` skill's Step 4). That report is a separate block, not a sitrep section.
