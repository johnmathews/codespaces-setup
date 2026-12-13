# Only opus and sonnet: Fable is never used

> Purpose
>
> Why the skills and setup now keep every Claude Code session and subagent off
> Fable, the two paths it had into a run, and what closes each.

## 1. Why

The day after per-unit model choice landed
([261212-model-and-effort-per-unit.md](261212-model-and-effort-per-unit.md)),
the user ruled Fable out: it is never worth its cost, and the only choice is
between `opus` and `sonnet` (2026-12-13).

Fable had two ways in:

1. **By name.** "The top tier" meant the strongest model the Agent tool lists,
   which is Fable. It got High-risk units, every second attempt after a failed
   review, and synthesis, planning and coordinator sessions.
2. **By inheriting.** Units marked `inherit`, Phase 1's engineers, reviewers and
   wide-survey consolidators omitted `model`, so they ran on the lead's model.
   `--model default` in hand-overs took the user's default. A lead on Fable put
   all of them on Fable.

Renaming the top tier fixes only the first.

## 2. Decisions

- **Name the two models outright.** `team-structure.md` says `opus` and
  `sonnet` and nothing else, never "the strongest model the tool lists". A
  model the tool adds later is not on the list until the user adds it.
- **Every dispatch names its model.** `inherit` is retired. An older plan's
  `inherit` reads as `opus`, so existing plans stay valid. The wide-survey
  script passes `model` to every agent and accepts only `sonnet` or `opus`.
- **The step-up ladder ends at `opus` at `xhigh`.** `sonnet` goes to `opus`,
  and `opus` goes to `xhigh`. Past that the unit has no step left, and a
  second failure stops it and asks the user, as before.
- **Hand-overs never use `--model default`.** A start that fails on the model
  name stops and asks, instead of falling back to the default.
- **The lead checks its own model at activation.** The skill cannot switch the
  model of the session it runs in, so it says so once and suggests
  `/model opus`.
- **Gates.** `check_plan.py` E9 now fails `fable` as well as `haiku`. A new
  warning, W6, flags a `Model:` naming neither `opus` nor `sonnet`. It is a
  warning because the field parser also reads prose lines that begin
  "Model:". `model_usage.py` fails when any agent or the lead ran on Fable.
  The drift scan guards the rule's text (`no-fable`).
- **A `PreToolUse` hook as backstop.** `configs/claude/hooks/block-fable.py`
  refuses Agent and Workflow calls that name Fable, and a `claude` start with
  `--model fable`. It applies to every session, not only engineering-team runs.
  It is deployed by `17-claude-skills.sh` and registered in
  `~/.claude/settings.json` by its own idempotent `--install`, and it fails open
  on input it cannot parse.

## 3. Not done

- The hook cannot see inheritance. An agent with no `model` under a lead on
  Fable runs on Fable without a tool call saying so. The naming rule and
  `model_usage.py` cover that case.
- The historical line in `docs/session-handover.md` §5 that records a test
  session on Fable stays as it is: it records what was observed.
