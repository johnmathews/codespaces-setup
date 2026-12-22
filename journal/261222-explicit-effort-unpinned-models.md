# Explicit effort levels and unpinned models

> Purpose
>
> Why the engineering-team skill stopped leaving effort to the default, and stopped naming model versions, after the Opus 5.6 and Sonnet 5.6 release.

## 1. Trigger

Anthropic released Opus 5.6 and Sonnet 5.6 at unchanged prices. Both default to Medium effort in the API, where Sonnet 5.5 defaulted to High. The question was whether that changes how the skill assigns models or effort.

## 2. What the transcripts showed

The skill wrote `Effort: default` and left `effort` out of the dispatch. Ten days of subagent transcripts on the main machine showed that is not one level:

- `sonnet` with no effort: medium, 110 of 110.
- `opus` with no effort: the lead's level (272), or medium under a high lead (107).

So the API change would not have lowered Sonnet dispatches, since they already ran at medium. But 231 of 307 recorded units say `effort: default`, and nobody can tell what they ran at.

## 3. Decisions

- **Name a level every time.** `opus` at `high`, `sonnet` units at `medium` (30 of 32 such units passed review first time at that level), High-risk units at `xhigh`, sessions at `high` or `xhigh`. `default` is retired: an old plan's `default` reads as `high` on `opus` and `medium` on `sonnet`. `check_plan.py` W7 warns on a non-level.
- **Name aliases, never versions.** This is John's rule: improvements should arrive with no upgrade work. `check_plan.py` W8 warns on a version ID. Both triggering evals now default to `--model opus`. The `modelSettings."claude-opus-5-5"` entry in `~/.claude/settings.json` is gone; the global `effortLevel: high` already covered it.
- **Keep releases apart in the record.** `run.yaml` records the alias, so `unit_outcomes.py --since YYYY-MM-DD` filters by run-ID date.
- **No change to which units go to `sonnet`.** The release notes praise Sonnet 5.6, but the table changes on the outcome count, not on release notes.

## 4. Not affected

Nothing in the repo calls the Messages API, so preserved thinking, always-on thinking, summaries, the structured-output `stop_reason` and fast mode don't apply. Opus 5.6 is a Covered Model; a work account under zero data retention may not resolve `opus` to it, and the skill already stops and asks when a model name fails.
