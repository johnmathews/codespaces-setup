# Model and effort per plan unit

**Status:** active. **Last updated:** 2026-12-12. **Last verified:** 2026-12-12 (`check_plan.py`, `check_run.py` and `unit_outcomes.py` selftests and the drift scan executed; no run has yet dispatched a unit under these rules).

> Purpose
>
> How the engineering-team skill chooses a model and an effort level for each
> unit of a plan, what happens when a unit fails its review, and how to read
> the record of what worked.

## 1. Where the rules live

| Rule | File |
| --- | --- |
| The table, and the step up after a failed review | `configs/claude/skills/engineering-team/references/team-structure.md` §"Choosing a model" |
| The `Model:` and `Effort:` fields of a unit, and the line at the plan gate | `phases/phase-2-planning.md` Steps 3 and 4 |
| Dispatching with the fields, stepping up, recording | `phases/phase-3-development.md` §"Implementation" |
| The record fields in `run.yaml` | `SKILL.md` §"`run.yaml`" |
| The model and effort of a whole session | [session-handover.md](session-handover.md) §4 |

## 2. The table

| The unit | Model | Effort |
| --- | --- | --- |
| Size S, Risk below High, with acceptance criteria | the mid tier (`sonnet`) | `default` |
| Risk High, whatever its size | the top tier (`fable`) | `xhigh` |
| Anything else | `inherit` (the lead's model) | `default` |

Phase 2 writes both fields into every unit. The plan gate names each unit that
differs from `inherit` and `default`, and the user can change any of them
before work starts.

## 3. After a failed review

1. A small miss: the lead fixes it. That is not a dispatch.
2. Anything larger: a second dispatch, one step up. The mid tier goes to the
   lead's model. Anything else goes to the top tier at `xhigh`.
3. A second failed review: the unit stops and the lead asks the user.

## 4. The record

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
fable   xhigh    2      2 (100%)    0        0
opus    default  9      8 (89%)     1        0
sonnet  default  6      4 (67%)     2        0

5 run(s) read; 17 finished unit(s) with a record, 3 without.
```

The numbers above are an example. The percentage is the first-time share of
the units that were completed. A low share on one row is the evidence for
moving that kind of unit up a tier in the table. The script reports and never
fails a build.

Two things the count leaves out:

1. A small miss the lead fixed in place after a review is not an attempt, so
   that unit counts as a first-time pass.
2. On a lane run the worker reports the three values in its status file, and
   the coordinator copies them into `run.yaml`.

## 5. Checks

| Check | What it catches |
| --- | --- |
| `check_plan.py` W5 | A unit with no `Model:` or no `Effort:` field |
| `check_plan.py` E9 | A `Model:` whose first word names the smallest tier. Fenced code is skipped, and a table with one row per unit is not read |
| `check_run.py` E8 | An `attempts:` that is not a whole number of 1 or more |
| Drift scan `unit-step-up` | The step-up rule leaving `team-structure.md` |

## 6. Limits

- The table is a judgement until the record has enough units to test it.
- A session cannot change its own effort. Work the lead does itself, such as
  disproving a finding in Phase 1, runs at the session's own settings.
- The top tier costs more. It goes only to High-risk units and to second
  attempts.
