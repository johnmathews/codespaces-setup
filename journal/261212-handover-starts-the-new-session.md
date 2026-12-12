# A hand-over can start the new session, on a chosen model and effort

> Purpose
>
> Why `/prompt` can now start the session it hands over to, how the model and
> effort of that session are chosen, and what the tests showed.

## 1. Why

The user asked three things about the engineering-team skill (2026-12-12):

- Does it recommend new sessions and parallel work reliably? It does.
- Does it choose a model and effort? Only for subagents. Every start command
  said `--model default` and carried no effort.
- Can the old session pass its prompt to the new one without stopping? The
  user first proposed sending it to a session they had already created.

## 2. Options considered

1. **Send to an existing session, pause on a model mismatch.** Works, but a
   sent message is plain text: it cannot run `/engineering-team`, and it does
   not count as the user's instruction.
2. **Type `/model` into the other session's tmux pane.** The only way to
   change a running session from outside. Undocumented, and the user's prompt
   box uses vim mode, so keystrokes can misfire.
3. **The old session starts the new one with `claude --bg`.** Chosen by the
   user. The model and effort are set at the start, and the hand-over is the
   launch prompt, which counts as typed input.

## 3. Decisions

- **Only when the user asked.** The new session runs with permission prompts
  off. The default stays: show the command.
- **The report opens with `claude attach <id>`.** The user's words: "whenever
  you create a session with --bg, tell the user how they can bring the session
  to the foreground and see it".
- **The model and effort rule lives in `team-structure.md`**, next to the
  rule for subagents. It applies to the shown command too, so a hand-over the
  user starts gets the same recommendation.
- **The table is a judgement.** Top tier with `xhigh` for synthesis and
  planning, top tier for the coordinator, mid tier for S-only work, `default`
  otherwise. No run has measured it.
- **Lanes stay as they were.** The user starts lane sessions.

## 4. What changed

1. `commands/prompt.md`: Step 4 chooses the model and effort; new Step 4c
   starts the session and checks it; Step 5 has a report shape for that case.
2. `team-structure.md`: new §"Choosing a model and effort for a session".
3. Pointers in `status-updates.md` §4.4, `phase-4-wrap-up.md` Step 5b and the
   `sitrep` skill.
4. `rule-ownership.md`: two rows. Drift scan: signature `session-model-floor`.
5. `docs/session-handover.md`: the rules' homes and the test table.

## 5. Tests

Seven short background sessions, all stopped and removed afterwards, and one
start that was refused. The
results are in `docs/session-handover.md` §5. Two findings shaped the rule:

- `--remote-control` swallows a prompt placed straight after it, so `--bg`
  and the prompt go last.
- A background session runs under `claude daemon run`, so it outlives the
  session that started it.

`claude attach` was not tested: it needs a terminal.

## 6. Left open

- The continue-or-move test may never load in a quiet solo run.
- The split into lanes is decided once, at the Phase 2 gate.
- Starting lane sessions the same way, with a model per lane.
