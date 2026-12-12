# Each plan unit gets a model and an effort, and a failed unit steps up

> Purpose
>
> Why the engineering-team skill now writes a model and an effort level into
> every plan unit, what it does when a unit fails its review, and how the
> outcome is recorded.

## 1. Why

The user asked whether the skill decides the model and effort dynamically for
different parts of a plan, and said it should (2026-12-12). Before this change:

- a small, low-risk unit went to the mid tier and everything else inherited;
- no dispatch set an effort level, because the rule named no level and the
  Agent tool sets one only when a skill asks;
- no unit went to a stronger model than the lead's;
- a unit that failed its review ran again on the same settings;
- nothing recorded which choice had worked.

## 2. Decisions

- **Three rows, by Size and Risk.** Small and well specified: mid tier. High
  risk: top tier at `xhigh`. Everything else: the lead's model.
- **The plan carries the choice**, as `Model:` and `Effort:` fields, so the
  user sees it at the gate and can change it.
- **One automatic step up.** A second dispatch runs one step up. A second
  failure stops and asks the user, which matches the two-round limit the lane
  gate already had.
- **The record is the first attempt's settings and the attempt count.** That
  is what tells whether the planned choice held.
- **Not built:** the proposal also named root-cause debugging and
  disconfirmation as work to send up. The lead does both itself, and a session
  cannot change its own effort, so no rule can reach them.

## 3. What changed

1. `team-structure.md` §"Choosing a model": the unit table and the step-up table.
2. `phase-2-planning.md`: the two unit fields, and a line at the gate.
3. `phase-3-development.md`: dispatch with the fields, step up, record.
4. `coordination-protocol.md` §3.5: a pointer to the step-up rule.
5. `SKILL.md`: `model:`, `effort:` and `attempts:` on a `run.yaml` unit.
6. `check_plan.py`: W5 (a field is missing) and E9 (a model below the floor).
7. `check_run.py`: E8 (an unreadable `attempts:`).
8. `scripts/unit_outcomes.py` (new): first-time passes per model and effort
   across a project's runs. Its selftest runs in `ci.yml`.
9. Drift scan signature `unit-step-up`; `rule-ownership.md` row.
10. `docs/unit-model-effort.md`.

## 4. Verified

The three selftests, the drift scan and the command-link check pass. The run
that made this change wrote its own record, and `unit_outcomes.py` read it. No
run has dispatched a unit under the new rule yet, so the table is untested.

## 5. Review

A subagent read the diff before the pull request and reported ten findings.
All were fixed. The ones that changed the design:

- `inherit` means the model of whichever session dispatches, so a High-risk
  unit now always names the top tier.
- The step-up table had no row for a lead on the mid tier or for a model the
  user set. It is now two rules: mid tier to the lead's model, anything else to
  the top tier at `xhigh`.
- `check_plan.py` read only the first `Model:` line and matched `haiku`
  anywhere in it. It now reads every value, skips fenced code and judges the
  first word.
- A lane worker cannot write `run.yaml`, so it reports the record in its
  status file and the coordinator copies it.
- `unit_outcomes.py` no longer falls back to an unrelated `runs/` directory,
  folds case, and takes the percentage over completed units.

## 6. Left open

- Tuning the table once the record holds enough units.
- A model per lane on the dashboard.
