# Session hand-over: starting the new session

**Status:** active. **Last updated:** 2026-12-13. **Last verified:** 2026-12-12 (seven background sessions started and read back on Claude Code 2.1.346; `claude attach` not exercised).

> Purpose
>
> Where the rules live for handing work to a new Claude Code session, how a
> session starts its successor in the background, and what was tested.

## 1. Where the rules live

| Rule | File |
| --- | --- |
| When to move to a new session | `configs/claude/skills/engineering-team/references/status-updates.md` §4 |
| The hand-over file, the start command and the report | `configs/claude/commands/prompt.md` Steps 4 and 5 |
| Starting the new session from the old one | `configs/claude/commands/prompt.md` Step 4c |
| The model and effort of the new session | `configs/claude/skills/engineering-team/references/team-structure.md` §"Choosing a model and effort for a session" |

The drift scan guards the model and effort floor with the signature
`session-model-floor`.

## 2. Two ways a hand-over ends

1. **The user starts the session.** This is the default. The report shows a
   start command and a paste line, and the user runs both.
2. **The old session starts it.** Only when the user asked, in the request or
   in a standing line in `CLAUDE.md`. The old session runs the start command
   with `--bg` and the paste line as the prompt, checks that the session
   started, and opens its report with `claude attach <id>`.

A standing line that turns this on for a project:

```markdown
When a session hands over to a new one, it starts the new session itself in the background.
```

## 3. Seeing a background session

1. `claude attach <id>` brings it to the foreground in the current terminal.
2. `claude agents` lists the background sessions.
3. `claude logs <id>` prints its recent output.
4. It is on Remote Control under its name.
5. `claude stop <id>` stops it. The conversation is kept.

## 4. Model and effort

The start command names a model and an effort, both always. The table in
`team-structure.md` gives `opus` at `xhigh` to synthesis and planning, `opus` at
`high` to the coordinator and everything else, and `sonnet` at `high` to a
session with only small units. The effort is never left out: without it the
session gets the user's settings or the model's default, and a release can move
the default (Sonnet 5.6 dropped it from high to medium). The model is the alias,
never a version ID, so each new release is picked up with no edit. It never uses `--model default`, which picks up the user's default model
and may be Fable, and never Fable itself: a hook refuses a start command that
names it ([unit-model-effort.md](unit-model-effort.md) §7). A model or effort
the user names, within `opus` and `sonnet`, beats the table. Inside the
new session, `/model <name>` and `/effort <level>` change both from the next
message.

No session can change another session's model or effort. The old session
chooses them at the start, which is the reason it starts the new session
instead of sending the hand-over to one that already runs.

## 5. What was tested

All on Claude Code 2.1.346, 2026-12-12, from a session in this repository.

| Claim | Result |
| --- | --- |
| `claude --bg` accepts `--model` and `--effort` | The session header read "Sonnet 5.5 with low effort", and "Fable 5.2 with xhigh effort" in a second run |
| It accepts `--dangerously-skip-permissions`, `--remote-control` and `--name` | The session showed "bypass permissions on" and "/remote-control is active" |
| A launch prompt is typed input | `/context` as the prompt ran the command |
| `/engineering-team …` as the launch prompt loads the skill | The session's transcript holds the command and the router's text |
| A prompt straight after `--remote-control` is lost | The session started "idle — send a prompt to start" |
| `--bg '<prompt>'` at the end of the usual command works | The prompt arrived with Remote Control active |
| A worktree of a trusted repository is trusted | Three sessions started in a worktree under `.claude/worktrees/` |
| A folder never opened in Claude Code is refused | "Workspace not trusted" |
| A background session outlives its starter | Its process sits under `claude daemon run`, whose parent is PID 1 |
| A message sent to an idle background session is delivered | The session replied to it |

Not tested: `claude attach`, which needs a terminal. The Claude Code docs
say a slash command inside a message between sessions arrives as plain text
(<https://code.claude.com/docs/en/cross-session-messaging.md>).

## 6. What stays out

- Lane hand-offs (`prompt.md` Step 4b): the user starts lane sessions.
- A model per lane on the dashboard.
- Typing `/model` into another session's tmux pane.
