# Model and effort per plan unit

**Status:** active. **Last updated:** 2026-12-13. **Last verified:** 2026-12-13 (the sync-skills test registered the hook; `check_plan.py`, `check_run.py`, `model_usage.py`, `unit_outcomes.py` and `block-fable.py` selftests and the drift scan executed; the hook deployed into a scratch HOME and refused a Fable dispatch; no live session has yet hit the hook).

> Purpose
>
> How the engineering-team skill chooses a model and an effort level for each
> unit of a plan, what happens when a unit fails its review, how to read the
> record of what worked, and what keeps Fable out.

## 1. Where the rules live

| Rule | File |
| --- | --- |
| The two models, the table, and the step up after a failed review | `configs/claude/skills/engineering-team/references/team-structure.md` §"Choosing a model" |
| The activation check on the lead's own model | `SKILL.md` §"Models" |
| The `Model:` and `Effort:` fields of a unit, and the line at the plan gate | `phases/phase-2-planning.md` Steps 3 and 4 |
| Dispatching with the fields, stepping up, recording | `phases/phase-3-development.md` §"Implementation" |
| The record fields in `run.yaml` | `SKILL.md` §"`run.yaml`" |
| The model and effort of a whole session | [session-handover.md](session-handover.md) §4 |
| The hook that refuses Fable | `configs/claude/hooks/block-fable.py` |

## 2. Two models: `opus` and `sonnet`

The skill uses `opus` and `sonnet` and nothing else. Fable is never used: the
user judged it never worth its cost (2026-12-13). Haiku stays below the floor.

Fable could reach a run two ways, and each is closed:

1. **By name.** "The top tier" used to mean the strongest model the tool
   lists, which was Fable. The rules now name `opus` and `sonnet` outright.
2. **By inheriting.** An agent that names no model runs on the lead's model,
   so a lead on Fable would put every such agent on Fable too. Every dispatch
   now names its model, and `inherit` is retired: an older plan's `inherit`
   reads as `opus`. Hand-overs start with `--model opus` or `--model sonnet`,
   never `--model default`, which picks up the user's default model.

The skill cannot change the model of the session it runs in. A lead on Fable
says so at activation and suggests `/model opus`.

## 3. The table

| The unit | Model | Effort |
| --- | --- | --- |
| Size S, Risk below High, with acceptance criteria | `sonnet` | `default` |
| Risk High, whatever its size | `opus` | `xhigh` |
| Anything else | `opus` | `default` |

Phase 2 writes both fields into every unit. The plan gate names each unit that
differs from `opus` and `default`, and the user can change any of them, within
`opus` and `sonnet`, before work starts.

## 4. After a failed review

1. A small miss: the lead fixes it. That is not a dispatch.
2. Anything larger: a second dispatch, one step up. `sonnet` goes to `opus`,
   and `opus` goes to `opus` at `xhigh`. A unit already on `opus` at `xhigh`
   has no step left.
3. A second failed review: the unit stops and the lead asks the user.

## 5. The record

A finished unit's `run.yaml` entry carries the model and effort of its first
attempt and the number of attempts. An attempt is one dispatch, or the lead
doing the unit itself (`model: lead`):

```yaml
- { id: W2, status: done, model: sonnet, effort: default, attempts: 2 }
```

`unit_outcomes.py` reads every run of a project:

```console
$ python3 ~/.claude/skills/engineering-team/scripts/unit_outcomes.py .
model   effort   units  first time  retried  abandoned
opus    default  9      8 (89%)     1        0
sonnet  default  6      4 (67%)     2        0
opus    xhigh    2      2 (100%)    0        0

5 run(s) read; 17 finished unit(s) with a record, 3 without.
```

The numbers above are an example. The percentage is the first-time share of
the units that were completed. A low share on one row is the evidence for
moving that kind of unit from `sonnet` to `opus`, or up in effort. The script
reports and never fails a build.

Two things the count leaves out:

1. A small miss the lead fixed in place after a review is not an attempt, so
   that unit counts as a first-time pass.
2. On a lane run the worker reports the three values in its status file, and
   the coordinator copies them into `run.yaml`.

## 6. Checks

| Check | What it catches |
| --- | --- |
| `check_plan.py` W5 | A unit with no `Model:` or no `Effort:` field |
| `check_plan.py` E9 | A `Model:` whose first word names `haiku` or `fable`. Fenced code is skipped, and a table with one row per unit is not read |
| `check_plan.py` W6 | A `Model:` that names neither `opus` nor `sonnet` (nor the retired `inherit`). A warning, because the parser also reads prose lines that begin "Model:" |
| `check_run.py` E8 | An `attempts:` that is not a whole number of 1 or more |
| `model_usage.py` | Run by hand: fails when any agent, or the lead, ran on Fable or below the floor |
| `block-fable.py` hook | Refuses an Agent or Workflow call that names Fable, and a `claude` start command with `--model fable` |
| Drift scan `no-fable`, `model-floor`, `unit-step-up` | The two-model rule, the floor or the step-up rule leaving `team-structure.md` |

## 7. The hook

`configs/claude/hooks/block-fable.py` is a `PreToolUse` hook on the Agent,
Task, Workflow and Bash tools. It exits 2 with the reason on stderr, which
Claude Code shows the model, and the model retries on `opus`.
`scripts/17-claude-skills.sh` deploys it to `~/.claude/hooks/` and runs its
`--install`, which adds one entry to `~/.claude/settings.json` and leaves the
rest of that file as it was. `/sync-skills` runs the same `--install` at the
end of every sync, so a machine that pulls the hook has it working at once. It applies to every session, inside the skill or
not.

What it cannot see: an agent that names no model inherits the lead's without
any tool call saying so. The skill's rule to name the model on every dispatch
covers that, and `model_usage.py` reports it afterwards. The hook fails open on
input it cannot parse, so a broken hook never blocks every tool.

## 8. Limits

- The table is a judgement until the record has enough units to test it.
- A session cannot change its own model or effort. Work the lead does itself,
  such as disproving a finding in Phase 1, runs at the session's own settings,
  Fable included if the user started it there.
