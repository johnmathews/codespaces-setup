# Phase 3: Development

> Loaded when an improvement plan exists with at least one open work unit.

## Announce the phase

Before any other action in this phase, tell the user in one plain-prose
line that you are entering Phase 3 (development). This is the per-phase
instance of the announce-every-transition rule, whose home is `../SKILL.md`
§"Announce phase transitions".

## Create a worktree before your first edit

Phase 3 work happens inside a git worktree, not the project's main checkout.
The worktree gives the whole cycle a single mergeable unit and protects
`main` from half-finished states between unit boundaries. The full
discipline lives in `../references/worktree.md` — **load it before your
first edit, not when you remember.**

The short version: use the `EnterWorktree` tool. The tool creates the
branch, places the worktree under `.claude/worktrees/`, and switches the
session into it. **The name depends on whether this run has lanes:**

| Role | Worktree / branch name |
| --- | --- |
| **Solo** | `eng-<plan-short-name>` — the `plan:` value from the improvement-plan frontmatter |
| **Worker** | **the name your hand-off prompt gave you** — conventionally `eng-<plan-short-name>-<lane>` |
| **Coordinator running a lane** | `eng-<plan-short-name>-<lane>`, same as any worker |

**A worker must never derive its name from the plan alone.** Every lane
reads the *same* plan, so `eng-<plan-short-name>` is identical for all of
them — the first session takes the branch and the rest collide on a name
that already exists. The lane suffix is what makes it unique, and your
prompt already carries it. If your prompt did not name a branch, that is a
defect in the hand-off: ask rather than guessing, because two lanes quietly
sharing a branch is worse than a pause.

**A solo session checks the name is free before taking it.** `git branch
--list 'eng-<plan-short-name>*'` — solo means this run has one lane, not
that the repo has one session (`../SKILL.md` §"You are never the only
session"), so the plan-derived name may already belong to somebody. If it
is taken, append a short discriminator; do not reuse or delete it. An
existing `eng-*` branch is live work until proven otherwise.

Only if `EnterWorktree` is unavailable in your environment, fall back to
the manual equivalent (substituting the name from the table):

```bash
git worktree add .claude/worktrees/<name> -b <name>
cd .claude/worktrees/<name>
```

**If the session is already in a worktree, use it — do not create another.**
Phase 1 creates one, so by Phase 3 there usually is one; and the user may
have started the session in one. Nesting splits the work across two
branches, so the PR ships half of it.

**Do not create a `.engineering-team/` inside the worktree.** `$RUN_DIR`
lives in the main checkout and is referenced by absolute path — resolve it
exactly as shown under "The run directory" in `../SKILL.md` (loaded this whole
run), keeping `--path-format=absolute`. A run dir placed inside the worktree is
deleted by Phase 4's cleanup, taking the evaluation report and the plan with
it, and no other session can see it.

If you find yourself running `pytest` or editing files in the
project root rather than under `.claude/worktrees/`, you have skipped this
step — stop, back out, set up the worktree, and start over. Phase 4
wrap-up assumes a worktree exists; without one, the merge step has
nothing to merge and the cycle ends in an uncommitted state.

## If this run has lanes

If you are a **worker** (the router worked this out from `$RUN_DIR/progress.md`
plus the prompt that started you), you own exactly one lane, and the rules are
narrower than the ones below:

- **One lane, one worktree, one branch, one PR.** Yours.
- **Work only inside your declared footprint.** Touching a file outside it is a
  **surprise** — record it in `status-<lane>.md`, flag it on the PR, and say
  where the fix lands. Don't quietly widen your scope; another lane may own that
  file.
- **Never write the plan or the dashboard.** If the plan is wrong, report it —
  the coordinator owns it. One artifact, one writer.
- **Never touch another lane's worktree**, even when it looks idle (§9 of
  `../references/multi-session.md` explains why that judgement is unreliable).
- Keep `status-<lane>.md` ticking as you go. It is scratch; the PR and the
  `/done` journal are the durable record.
- **Pass the gate before `/done`.** When you believe the unit is complete,
  commit and push your branch — **no PR** — then send `GATE-REQUEST` to the
  coordinator. `/done` will refuse to open a PR without a `Verdict PASS`
  (`../references/coordination-protocol.md` §3). If no verdict arrives, resend
  once, then stop and say so. Never self-clear.

If you are the **coordinator**, load `../references/multi-session.md` *and*
`../references/coordination-protocol.md`, and follow both: you own the plan, the
dashboard, memory, and the gate, and you reconcile — you do not reach into lanes
and you do not run one. Arm the liveness monitor and the reconciliation tick
(§5 of the protocol) before the first lane starts, so a silent lane looks
different from a working one.

- **Run the integration gate whenever the set of gate-passing lanes changes** —
  including after a resubmit, not only at the end. Create your own throwaway
  worktree `eng-<plan>-integration`, merge every passing lane branch into it,
  and run the full suite (the browser suite only as "Which tests to run, and when"
  says), build, and lint. Green greenlights the merges to the
  user in the recorded order; red attributes the failure to a seam and `ADVISE`s
  the owning lane. The tree is a **probe, never merged** — delete and rebuild it
  freely (`../references/coordination-protocol.md` §4).

## Progress reporting (read first)

Phase 3 reports every work-unit transition to the user in plain prose **and
records it in `$RUN_DIR/run.yaml` in the same action.** The announcement is for
the human in the room; the file is for the next session, which cannot read this
conversation. Doing one without the other is the bug this pairing exists to
prevent — a unit "reported complete" in chat is invisible to every later run.

- Announce "Starting W<n>: <title>" immediately BEFORE dispatching the
  first subagent for that unit (or, if you handle it yourself,
  immediately before the first edit) → `status: in-progress`.
- Announce "W<n> done: <title>" AFTER your lead-engineer review step
  passes and the unit's checks are green (§"Which tests to run, and when") → `status: done`.
- Announce "W<n> abandoned: <reason>" instead of "done" if the unit
  cannot complete in this session → `status: abandoned` with `why:`. File
  it as an issue and add `issue: <n>` to the unit, unless the user dropped
  it on purpose (`~/.claude/skills/issues/references/issues.md` §1).
- Anything found along the way that this run will not fix goes in
  `$RUN_DIR/follow-ups.md` when it is found, with its severity and grade.
  `/done` files them in Phase 4 (`~/.claude/skills/issues/references/issues.md` §1 and §2).
- Every started unit must be reported as either done or abandoned before
  the session ends — never leave a unit's status unaccounted for. With
  `run.yaml` this is now checkable rather than remembered: before ending,
  read it back and confirm no unit is still `in-progress`.

Set `phase: 3` in `run.yaml` when you enter this phase.

These announcements are the minimum. On a long or multi-agent stretch the user
also gets a pulse when subagents start and return, and a sitrep whenever they
ask how it is going (`../references/status-updates.md`).

## Pausing for user input

If during Phase 3 you encounter a decision that genuinely needs user
input, stop work on the current unit and ask the user directly (use the
AskUserQuestion tool or a plain question), then wait for the answer. Do
not pick on the user's behalf and do not silently continue. Ask when:

1. Architecturally distinct alternatives both have merit and the choice
   has downstream consequences.
2. A change would alter the user's stated non-goals.
3. Anything is irreversible (data deletion, schema migrations not
   authorized by the plan, force-pushes).
4. A public-API change the plan didn't explicitly mandate is needed.

Do NOT pause for: naming/formatting/comment style; two implementations
with identical observable behavior; minor refactors inside a unit that
don't change scope; anything the plan already implicitly authorizes.

## When the LAST unit completes

Completing the final unit in the plan is your cue to enter Phase 4
wrap-up, not your cue to stop. The cycle hasn't ended yet — the worktree
still needs to be merged, the cumulative commit still needs to land on
`main`, and the run needs a summary.

Announce the transition, load `phase-4-wrap-up.md`, and follow its steps.
Its Step 0 shows a user-visible change running locally before anything is
pushed (`../references/local-stack.md`); when the user is iterating on
something they can see, keep that stack running through Phase 3 as well, so
each unit shows on a reload.
**Step 1 is to run `/done` — that step is mandatory regardless of how
light wrap-up looks.** Writing a journal entry manually and merging
without `/done` is a contract violation, even if the work is fully
committed and tested. `/done` runs security scan, code review, and lint
that the unit-by-unit dev loop skips.

Stopping directly after the final unit is a bug: it skips the merge, the
commit, and the summary the cycle is supposed to end with, and leaves
uncommitted work stranded in the worktree.

---

The goal is to implement the improvement plan using a test-driven development approach.
Only begin this phase when the plan from Phase 2 is complete and coherent.

### Approach: Documentation First, Then Tests, Then Code

For each work unit in the plan, follow the order appropriate to the work unit's content.

### The red observation is required, and it is reported

**Every behavioural test this phase writes must be *observed* to fail
without its fix, and the observation is reported with the unit.** Not
"should fail initially" — run it, see red, say so. One line with the unit's
completion is enough:

> W3: `test_ingest_skips_blank_header` failed before the fix (`AssertionError:
> expected 4 rows, got 5`), passes after.

This is not ceremony, and it is not the same as the suite being green
afterwards. It is the only control in this skill with a **recorded catch of
a confident false finding**: a specific, mechanistic, high-value finding
about a spreadsheet ingest turned out to be false, and what caught it was
reverting the fix, expecting red, and getting green — because the layer
below had already handled the case (`../references/general-guidelines.md`,
"Name what would refute it, then go and look").

A test that passes with the fix reverted proves nothing about the fix, and
**why** it passes either way is usually the more interesting finding — the
bug was elsewhere, or was never there. Chase it rather than deleting the
test.

If a unit genuinely has no behavioural test to redden — a doc fix, a config
change — say that instead of staying silent. An unreported red observation
and an impossible one look identical in a summary, which is how this
degrades into the "should" it used to be.

**A pin test is the one test meant to pass before the change.** It pins
behaviour that already works, so the change can't break it unnoticed: the
safety net written before a refactor, or the neighbouring case beside a bug
fix. Green before the change is right for a pin, and it is not the unit's red
observation. Three rules keep it honest:

- **Call it a pin in the report**, so green-before reads as intended rather
  than as a test that proves nothing:

  > W5: `test_export_keeps_column_order` is a pin: green before and after;
  > seen red when the sort was removed by hand.

- **See it go red once, by breaking the behaviour it pins by hand**: a
  one-line edit, undone straight after. A pin that can't go red guards
  nothing. When breaking it is not cheap, say the pin was not seen red.
- **A pin never stands in for the change's own test.** A unit that adds or
  fixes behaviour still needs a test of that behaviour, seen red. A pure
  refactor, whose whole point is that behaviour does not change, may have
  only pins; say so.

**Code work units** (the work unit modifies or creates executable code):
1. **Documentation:** Write or update the relevant documentation first. This forces
   clarity about what the change should accomplish before writing any code.
2. **Tests:** Write the tests that will verify the change, **run them, and confirm
   they fail** (red phase of TDD) — see "The red observation is required" above.
   For existing test modifications, update tests to reflect the new expected
   behavior.
3. **Code:** Implement the change to make the tests pass. Keep changes minimal —
   make the tests green, nothing more.
4. **Verify:** Run the checks for what the unit changed. All must pass before moving to the next unit.

**Bug fix work units** (the work unit fixes a bug found during evaluation or triage):
1. **Reproduce:** Write a failing test that reproduces the exact bug, and **run it
   and watch it fail before writing the fix.** Quote the failure when you report
   the unit. A bug-fix unit whose test was never seen red has not established that
   the bug existed — and a [SUSPECTED] finding that turns out to have been a
   misreading is exactly what this catches, at the cheapest possible moment.
2. **Fix:** Implement the minimal code change to make the test pass.
3. **Verify:** Run the checks for what the unit changed, to confirm no regressions.

**State-transforming work units** (DB migrations, data backfills, file-format
upgrades — anything that reshapes existing persistent data):

The failure mode here is **data-shape, not code-shape** — standard tests verify
the resulting schema, but the real bugs live in data shapes synthetic fixtures
don't reproduce. Apply two extra disciplines on top of normal tests:

1. **Probe the real data first.** Before designing the transform, query the
   actual store (or a snapshot) for anomalies the transform assumes away —
   orphan FK references, NULLs in "populated" columns, duplicates that would
   violate a planned UNIQUE, CHECK violations, encoding oddities, mixed-type
   columns. Real stores accumulate these; synthetic data omits them. If the
   store is untouchable, ask the user to run the probe queries.
2. **Re-runnable from any partial state.** If the runtime doesn't roll back
   mid-transform on failure (SQLite `executescript`, shell scripts, ad-hoc
   fixers), an aborted run leaves leftover state that breaks the next attempt.
   Drop intermediates at the top, use idempotent operations
   (`DROP IF EXISTS`, `INSERT OR IGNORE`), assume any step might fail.

Tests must include at least one "dirty" prod-shaped fixture (orphans, dupes,
partial-failure leftovers) and assert the transform completes. Schema-only
tests on a fresh DB cover the destination, not the journey — say so explicitly
when reporting status.

**Non-code work units** (documentation fixes, config changes, YAML/markdown updates,
CI/CD workflow creation, .gitignore updates, etc.):
1. Make the changes directly.
2. If the change affects something testable (e.g., a CI workflow), validate it where
   possible (e.g., lint the YAML, dry-run the workflow).
3. No TDD cycle needed — do not write tests for markdown or configuration.

**Verification work units** (the unit's deliverable is an **observation**, not a
diff — see "Verification units" in `phase-2-planning.md`). These come from
[SUSPECTED] findings the plan chose to settle rather than fix, from a new gate
that has to be shown going red, and from claims a doc or spec makes that nothing
has ever checked.

1. **Re-read the claim under test** as the plan quoted it. If the plan's wording
   drifted from the report's, go back to the report — the finding is the source.
2. **Make the observation by the planned method.** Do not substitute a cheaper
   one. The method was chosen because it *differs* from whatever produced the
   belief; swapping in the original check reproduces the original mistake, which
   is the specific failure the stale-`$VIRTUAL_ENV` story in
   `../references/general-guidelines.md` records.
3. **Record the result verbatim** — the command and its actual output, or the run
   id and the log line. Paraphrasing an observation downgrades it to hearsay.
4. **Grade what you now know** — [VERIFIED] / [SUPPORTED] / [SUSPECTED] — and
   **write the regrade back into `$RUN_DIR/evaluation-report.md`**, naming the
   unit that settled it. A verification unit that changes nothing in the report
   has produced evidence and thrown it away.
5. **A disconfirmed finding is a successful unit.** Report it that way: "W5:
   settled — the finding was wrong, here is the output." Then check whether any
   other unit was planned on top of it, and say so if one was. Deleting the unit
   and moving on hides the most useful result this phase can produce.

Its "done" is the observation existing, not the observation being favourable.
Never leave a verification unit `in-progress` because you did not like the answer.

### Test Runner Detection

Automatically detect the project's test framework(s):
- Look for `pytest.ini`, `setup.cfg [tool:pytest]`, `pyproject.toml [tool.pytest]` → pytest
- Look for `package.json` with test script, `jest.config.*`, `vitest.config.*` → npm test / jest / vitest
- Look for `go.mod` → go test
- Look for `Cargo.toml` → cargo test
- Look for `Makefile` with test target → make test
- Multiple test runners may coexist (e.g., Python backend + JS frontend)

### Which tests to run, and when

**After each work unit, run the checks for what it changed.** If one fails, fix it before proceeding.

- **What to run:** the unit and API tests, lint and types of each part the unit touched, with CI's own
  commands, coverage included. Of the browser suite, run only the specs for the screens that changed.
- **What CI runs:** the full browser suite. Read its result before calling the change shipped.
- **When CI does not run on every push,** or there is no CI, nothing else will run the rest: run
  every suite locally before the push.
- **One full suite at a time.** Several sessions share the machine, so only one runs a full suite.

The user set this on 2026-12-25 (policy TE-17). A project's own rule in `CLAUDE.md` wins.

The one full suite run after all work units are complete is `/done`'s, in Phase 4. Do not add another
here. That run generates the HTML coverage report (Phase 1 only records the percentage):
- **Python (pytest):** `coverage run -m pytest && coverage html` → `htmlcov/`
- **JS/TS:** `npx c8 --reporter=html` or `nyc --reporter=html`
- **Go:** `go test -coverprofile=coverage.out ./... && go tool cover -html=coverage.out -o coverage.html`
- **Rust:** `cargo tarpaulin --out html`

Include that coverage percentage in the run's summary alongside the Phase 1 baseline for comparison.

### Implementation

Launch subagents to implement work units (dispatch mechanics:
`../references/team-structure.md`). Units without dependencies can run in parallel
using subagents that work on different files. Units with dependencies must run sequentially.

**This is the one phase where the agent type matters.** An implementing subagent
must have `Edit`/`Write` — the default type does, but a read-only type will
investigate the unit competently and then be unable to change a single file. See
"Choosing an agent type" in `../references/team-structure.md`.

**The unit's plan fields say what it runs on.** Pass the unit's `Model:` and
`Effort:` to the dispatch. Always pass `model`, even when it matches this session's:
an omitted model inherits the lead's, which may be Fable. Always pass `effort` too:
an omitted effort is not one known level. An older plan's `inherit` means `opus`, and
its `Effort: default` means `high` on `opus` and `medium` on `sonnet`. The fields come from the table in
"Choosing a model" in `../references/team-structure.md`: a unit sized S, with risk
below High and with acceptance criteria, goes to `sonnet`, never below it; a unit at
High risk goes to `opus` at `xhigh`; every other unit goes to `opus`. No unit runs on
`fable`.

**Do not create nested worktrees here.** This session is already in one; parallel
units inside it use subagent parallelism. That is the right rule for a solo run —
but do not over-read it:

> **Subagent parallelism is for units inside one lane. Session parallelism is for
> lanes.** A subagent shares your worktree and cannot own a PR. A session owns a
> worktree, a branch, and a PR, and has its own context. When a plan genuinely
> splits into lanes with disjoint footprints, the answer is separate *sessions*
> (Phase 2's Step 3.5 and `../references/multi-session.md`), not nested worktrees
> and not subagents. Nested worktrees are wrong in both cases.

**What every implementing subagent reads.** A subagent starts with an empty
context and knows only what its brief points it at. A brief that points only at
its unit sends it in without the goal, without the user's rules, and without
knowing what the neighbouring units change. Each brief lists these, by
**absolute path**: `$RUN_DIR` is in the main checkout and the subagent works in
the worktree, so a relative path finds nothing.

1. **`$RUN_DIR/request.md`**: what the user asked for, in their own words.
2. **The whole improvement plan**, including its non-goals and the
   constraints, open questions and lessons sections at the end. Its own unit
   is the task; the rest tells it what other units own, so it neither redoes
   nor breaks them. On a plan of more than about ten units, point it instead
   at its own unit, the frontmatter index, the sections at the end, and any
   unit whose footprint overlaps or sits next to its own.
3. **The definition of done**: `done_when:` from `run.yaml`, quoted in the
   brief.
4. **The project's own rules**: `CLAUDE.md` or `AGENTS.md`, and any ADR or doc
   that covers the unit's footprint.
5. **The evaluation report's summary and the findings its unit cites** (the
   unit's **Findings** field). It may read the rest of the report when the
   unit turns out to reach further.
6. **The lead's notes**, in the brief itself.

**What goes in the plan and what goes only in the brief.** Writing a brief is
when the lead notices what exists only in its head. A fact that will still be
true for later units, or for a session after a hand-over, goes **into the plan
first**, then the brief quotes it. Examples: a contract another file depends on
("the nightly job expects a list of dicts"), which unit owns which file, what
an earlier unit changed that this one builds on, a dependency between units.
A one-off note for this dispatch only ("report back before you touch the
migration") goes in the brief alone.

**Never the conversation transcript.** It is large and mostly irrelevant, and
anything in it that matters belongs in the plan or `request.md` by the rule
above.

**The brief also states the limits**: edit, test and create files only in the
worktree; read the main checkout and `$RUN_DIR` but never write to them; don't
commit, push or open a PR, because the lead reviews the diff and `/done` commits
it in Phase 4; and stop and report, rather than decide, when the unit can't be
done inside its footprint or without breaking a constraint.

**When the unit adds or changes user-facing errors**, the brief must tell the
implementer to read and apply the
[User-facing errors rule](../references/general-guidelines.md#user-facing-errors-what-and-why),
using its absolute path. Don't assume the subagent has loaded this phase doc.

**Before the first dispatch, check the run's files**: `scripts/check_run.py
"$RUN_DIR"` and `scripts/check_plan.py`. A plan whose unit list disagrees with
`run.yaml` sends every subagent in with a wrong picture of who owns what.

**Before each dispatch, check these fields of the unit.**

- **Dependencies:** every unit it names as a hard dependency is `done` in
  `run.yaml`. If one isn't, the unit waits, and the sitrep says why.
- **Acceptance criteria:** the brief quotes them, and the review judges the
  unit against them. If they are missing or too vague to judge ("works",
  "tests pass"), write them into the plan before dispatching, and mention the
  addition in the next update. `check_plan.py` warns about a unit with
  either field missing (W3, W4). Criteria the lead makes up only in the
  brief are lost at a hand-over, and the review has nothing written to
  check against.
- **Model and Effort:** both fields are in the plan. If either is missing,
  take it from the table in `../references/team-structure.md` §"A unit's
  model and effort come from the plan", write it into the plan, then
  dispatch. A worker does not write the plan: it takes the value from the
  table, dispatches, and reports the gap to the coordinator.
  `check_plan.py` warns about a unit missing either (W5).

Each implementing subagent should:
- Read the files listed above, then its own unit in full
- Follow the doc → test → code order strictly
- Do not assume how existing code works — read it before modifying it
- Do not assume tests will pass — run them and check the actual output
- For browser UI, give meaningful DOM elements stable, descriptive `id`s
  (see the "Stable element ids" rule in `../references/general-guidelines.md`)
  so elements can be discussed and tested precisely
- Run tests after implementation
- Report back: what was done, what tests pass/fail (with the red
  observation, and which tests are pins), any issues encountered, which of
  the files above it read, how it meets each acceptance criterion, and how
  the change keeps to the plan's constraints and the user's request

As Lead Engineer, review each completed unit before marking it done. Check:
- Does the implementation match the plan, and does it meet each of the unit's
  acceptance criteria?
- For user-facing errors added or changed by the unit, trigger a representative
  failure and check the message the user actually sees against the
  [User-facing errors rule](../references/general-guidelines.md#user-facing-errors-what-and-why).
  An exit code, HTTP status, or log entry alone doesn't verify the message.
- Does it keep to the plan's constraints and the user's request in
  `request.md`? Check this against the files, not memory: a rule the lead
  forgot is a rule the review misses.
- Are the tests meaningful (testing behavior, not implementation)?
- Is the documentation accurate and clear?
- Were any unnecessary changes introduced?
- **Docs touched?** If the unit changed a public API, env var, setup step,
  deploy step, or any other behaviour a living doc describes (README, spec,
  runbooks, security/controls registers), the matching doc MUST be updated in
  **this same unit** — or you must state explicitly why no doc change is needed.
  A unit that alters behaviour but leaves the living docs stale is not done.
  **Re-stamp the affected doc; don't append to it.** Replace the `Last updated` /
  `Last verified` dates and the evidence link — the stamp is a fixed-size state
  record, not a log. The test: *if you are adding a clause rather than replacing
  one, the content belongs elsewhere* — the journal, an ADR, the spec body, or the
  verification doc (routing table in `../references/documentation-model.md` §8).
- **New ADR?** It updates `docs/adr/in-force.md` in this same unit: its number on
  an accounting line, the bullet it changes rewritten, and any ADR it replaces moved
  to its new line (`../references/documentation-model.md` §1.3). The gate catches a
  missing number. Only the review catches a bullet that still states the old rule.

**When the review sends a unit back.** The cause is an unmet acceptance criterion
or a bug with a concrete failure. Style and taste are notes, and they never send a
unit back.

1. **A small miss:** fix it in place. That is not a dispatch.
2. **Anything larger:** dispatch the unit again, **one step up** from the first
   dispatch, with the review's findings in the brief. The steps are in
   `../references/team-structure.md` §"A second dispatch runs one step up": `sonnet`
   goes to `opus`, and `opus` goes to `opus` at `xhigh`. Nothing goes to `fable`.
3. **A second failed review:** stop the unit and ask the user
   ("Pausing for user input" above), saying what failed twice. Two failures mean the
   unit's spec is wrong. The answer is either a corrected spec and a third attempt, or
   the unit is abandoned with that reason.

**Record what the unit ran on.** When a unit is done or abandoned, its `run.yaml`
entry gains the model and effort of its first attempt and the number of attempts:
`{ id: W2, status: done, model: sonnet, effort: medium, attempts: 2 }`.

- **An attempt** is one dispatch of the unit, or the lead implementing it itself. A
  fix the lead makes after a review is not an attempt.
- **The model** is the alias that ran, in lower case (`opus`, `sonnet`). Write `lead`
  when the lead did the first attempt itself.
- **A unit abandoned before any attempt** gets none of the three fields.
- **On a lane run** the worker does not write `run.yaml`. It writes the three values
  in the unit's tick in `status-<lane>.md` ("W2 done: sonnet, default, 2 attempts"),
  and the coordinator copies them into `run.yaml` when it reconciles.

`../SKILL.md` §"`run.yaml`" owns the fields.

**Progress cadence (recap).** For every work unit you touch in this phase:
announce "Starting W<n>: <title>" before dispatching the first subagent (or first
edit), then "W<n> done: <title>" after your review confirms the unit is green, or
"W<n> abandoned: <reason>" if you give up on it. Never leave a started unit
unaccounted for at the end of a session.

### Journal Entry

**Do not write the journal entry here.** The `/done` skill in Phase 4 handles journal writing
(its Phase 7b). Writing it here would create a duplicate. Instead, ensure the work done during
Phase 3 is captured in the conversation context so `/done` can include it in the journal.

If NOT using `/done` (e.g., non-git project with Simple Wrap-Up), write the journal entry here:

Filename format: `YYMMDD-descriptive-name.md` (e.g., `250321-security-fixes-and-test-coverage.md`)

The journal entry should document:
- What was changed and why
- Key decisions made during implementation
- Issues discovered during development that weren't in the original plan
- Test coverage changes
- Infrastructure and tooling changes
- Any remaining concerns or follow-up items
