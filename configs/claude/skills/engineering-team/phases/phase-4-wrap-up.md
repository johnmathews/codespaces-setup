# Phase 4: Wrap up

> Loaded when the last work unit of the improvement plan has been
> reported done and no open units remain.

## Announce the phase

Before any other action in this phase, tell the user in one plain-prose
line that you are entering Phase 4 (wrap-up). This is the per-phase
instance of the announce-every-transition rule, whose home is `../SKILL.md`
§"Announce phase transitions".

## How the phase ends

Phase 4 always ends with an explicit closing statement to the user:
either the cycle is complete (plan exhausted, work merged, CI green), or
work remains for a follow-up session — in which case produce the
copy-paste next-session prompt from Step 5b below.

Whichever it is, the phase ends with the session verdict, in the final
sitrep's "Session" section, followed only by "Heads-up" and "Needs from
you": whether this session can now be closed, or, if it cannot, the one
thing blocking it and what would clear it. That rule's home is `../SKILL.md`
§"Closing a run"; it applies here after Step 4's closeout and any Step 5
handoff, because those are the last actions that can leave something
outstanding.

---

This phase handles committing, merging, pushing, and CI verification.

**It runs automatically whenever Phase 3 ran — and only then.** Do not ask the
user whether to run it after development; it is the final step of the Build
cycle, not a separate request. But a partial cycle does **not** reach here: if
the user asked only to "evaluate" or to "plan", the artifact is the deliverable
and there is nothing to merge (`../SKILL.md`, "Decide which phase to load").
Running `/done` and merging at the end of an evaluation-only run is a scope
violation, not thoroughness.

**Those runs still have to be closed, and they close themselves** — at the end
of Phase 1 or Phase 2, via "Closing a run" in `../SKILL.md`. Do not read "Phase
4 is the only place that closes a run" out of this section; that reading is
what left worktrees, branches, and live `current.txt` pointers behind after
an evaluation-only run — no step existed anywhere that would remove them.

### Step 0: Show it running locally (user-visible changes)

Before `/done` pushes anything, bring up the project's local stack from the
worktree and give the user the link, how to sign in (the standard demo login),
and what to try. Wait for their look before Step 1, unless they said to go ahead. Keep their login and
data: the data folder lives outside the worktree and is never reset unasked.
The rule, its exceptions and how to seed demo data are in
`../references/local-stack.md`; load it now. A change with nothing to see skips
this step in one line.

### Step 1: Run `/done` (mandatory)

Run the `/done` skill to get all quality checks: CI/CD verification, documentation updates, tests,
security scanning, code review, linting, journal entry, and committing.

**`/done` is mandatory and cannot be skipped.** Not running `/done` is a contract violation of the
wrap-up phase, even when work appears to be already committed and tested. `/done` runs many phases
(sanity → CI/CD config → docs → tests → security → code review → lint → journal → commit → push),
and several of them — security scan, code review, lint — typically have **not** been run by the
unit-by-unit development loop. Skipping `/done` silently skips those checks.

**"Don't push" does not mean "don't run /done".** If the user has told you not to push (e.g., they
want to review the merge before publishing), that constrains only the final push step inside `/done`.
Every other phase of `/done` still runs. The same applies to "don't merge", "don't open a PR", and
other narrow constraints — they constrain a single step, not the whole skill. Do not infer broader
permissions from narrow restrictions.

Adapt `/done` to the project type:
- **Non-coding projects** (documentation repos, config collections, Ansible playbooks, notes):
  skip tests if no executable code exists; only lint if a relevant linter exists.
- **Mixed projects** (e.g., some code + mostly config/docs):
  apply test/lint only to executable code portions.

**If `/done` is not installed on this machine, run its steps inline.** The
skills in this family (`/done`, `/merge-push`, `/prompt`) are personal
assets, deployed together — but this skill can be invoked on a machine that
has only some of them, and "mandatory and cannot be skipped" then reads as a
contract violation with no defined behaviour, which is worse than a
degraded path. So:

1. Check whether the skill is available before asserting it is mandatory.
2. If it is missing, **say which one**, then do its work in order: full test
   suite, lint, security scan, self-review of the diff, docs check, journal
   entry, commit, push, open the PR, watch CI.
3. Note the substitution in the summary. An inline equivalent is not the
   same thing — `/done` carries checks this list names but does not specify
   — and the user should know which they got.

What is **not** acceptable is skipping the security scan, the code review,
and the lint because the skill that usually runs them is absent. Those are
the steps the unit-by-unit dev loop does not cover, which is the entire
reason Step 1 exists.

`/done`'s Phase 7a files this run's follow-ups as issues. Point it at
`$RUN_DIR/follow-ups.md` and at every [SUSPECTED] finding the run did not
settle, which is filed as `investigation` (`~/.claude/skills/issues/references/issues.md`). An
inline `/done` does the same.

After `/done` (or its inline equivalent) completes, verify:
1. `git status` shows a clean working tree (zero uncommitted changes).
2. `git log --oneline main..HEAD` shows clean, well-described commits.
3. The journal entry was written by `/done` (not by you manually before invoking it).

### Step 1.5: Living-docs reconciliation (mandatory before merge)

Before merging, do a forced reconciliation of the change against the project's
**living docs** — the docs that describe current truth and actively mislead when
stale: the README, the spec, runbooks, and any controls/security registers
(`/docs/`), plus CLAUDE.md.

1. Diff the branch against `main` (`git diff --stat main..HEAD`) and identify
   any change to public APIs, env vars, config, setup steps, deploy steps,
   commands, or documented behaviour.
2. For each such change, name **which living doc describes it** and confirm that
   doc was updated in this branch. List them explicitly, e.g.
   "changed deploy step → `docs/runbooks/deploy.md` updated ✓".
3. If a living doc was affected but **not** updated, update it now (in this
   branch, before merge) and **re-stamp** it — replace the `Last updated` /
   `Last verified` dates and the evidence link rather than appending to what is
   there. The test: *if you are adding a clause rather than replacing one, the
   content belongs elsewhere* (routing table in
   `../references/documentation-model.md` §8). A session that appends one clause per pass is how a stamp
   becomes a wall of text nobody reads — including its warnings.
4. If the branch adds or supersedes an ADR, confirm the digest of decisions in
   force (`docs/adr/in-force.md`, `../references/documentation-model.md` §1.3)
   states the new rule, not only the new number.
5. If nothing living was affected, say so explicitly — do not let it pass
   silently. "No living docs affected by this change" is a required statement,
   not an omission.

This is the human-side complement to the CI doc-freshness gate: the gate catches
broken links and missing stamps; this step catches a doc that is still
well-formed but no longer *true*.

### Step 2: Confirm CI is green on the PR — before you merge

`/done` has already pushed the branch, opened the PR, and watched CI on it (its
Phase 8). So by the time you get here the work is on a PR, not on `main`.

**Confirm the PR is actually green before merging it, not after.** The
remediation for a red check is "fix it on the branch and push" — which is only
available while the branch is still unmerged. Verifying after the merge finds
problems at the one moment you can no longer act on them.

1. `gh pr checks <pr>` — every required check green, and **named**.
2. If any check failed, fix it **on the branch** and push; CI re-runs on the PR.
   Repeat up to 3 times, then flag to the user. Fixing forward on `main` is not
   an option here, because the change never lands there red.
3. If a required check is stuck at "Expected — Waiting for status", it is almost
   certainly a path-filtered workflow that never started. See "Making a check
   required" in `../references/worktree.md` — that is a repo config bug, not
   something to wait out.

**A project that lands by direct push or local only has no PR**
(`../references/shipping.md`). There, the checks before landing are the suite
and linter `/done` ran on the branch, and CI runs on `main` after the push:
`/merge-push` Step 2C watches it and fixes forward at once if it goes red.

Apply the vocabulary rule: **"green" means an executed check that passed, and you
can name it.** A check that was skipped, or that cannot fail, is not evidence
(`../references/general-guidelines.md`).

### Step 3: Merge & Cleanup

Only once Step 2 is satisfied. Run `/merge-push` to merge and clean up. It reads
how the project lands a change from the `## Shipping` section of its `CLAUDE.md`
(`../references/shipping.md`): squash-merge the PR once green, merge into `main`
and push it, or a local merge with no remote. It checks for conflicts, and asks
for explicit confirmation unless the project lets the agent merge
(`../references/shipping.md` §1.1).

**If `/merge-push` is absent**, do the same thing by hand and say you did:
confirm no conflicts with `main`, ask the user explicitly (same exception), then land it the way
the project's `Lands by:` line says: squash-merge the green PR
(`gh pr merge --squash`), push the rebased branch to `main`, or merge locally
where there is no remote. Then remove the worktree and delete the branch.

**Merge is the irreversible step, so someone always has to have allowed it:** the
user's "yes" to this merge, or the project's `Who merges: the agent` line with its
conditions met. Never merge because the PR looks ready — a green PR is a fact about
the PR, not permission.

Do not consider the work complete until CI was green *and* the work is on
`main`: on the PR before it merged, or on `main` after a direct push. When the
run's `done_when:` names environments, it is complete once their `Check:`
commands show it live there.

### Step 3.5: Reconcile the lanes (multi-lane runs only)

Skip this unless the run has lanes and you are the coordinator.

The run is not complete until **every lane is merged, or explicitly abandoned
with a reason**. Read the dashboard and check each one against reality
(`gh pr list --state all`), not against what the board last said. Then:

1. Update `progress.md` to final state.
2. For any lane still open: say so plainly, name the blocker and its owner, and
   do not describe the run as complete. "Five of six lanes merged" is a true
   sentence; "the plan is done" is not.
3. Fold anything learned from the lanes' surprises into the plan before closing
   it, so a later reader sees what actually happened rather than what was
   intended.

### Step 4: Summary

Present a brief summary to the user:
- What was evaluated/planned/implemented
- The PR number and the merge commit hash (from `git log -1 --oneline`)
- CI status — **named checks**, green before the merge
- Any issues encountered during wrap-up
- What was reaped by `/done`'s housekeeping (stale worktrees/branches), if anything
- Any sibling skill that was missing and run inline instead (Steps 1 and 3)
- **Every [SUSPECTED] finding that is still [SUSPECTED].** A verification unit
  either produced a result or it did not, and if it did not, the finding leaves
  this cycle unsettled and must be named as such — with what would settle it.
  Silence here reads as "resolved", and the finding then disappears: it is not
  in the diff, and nobody re-reads a closed run's report. Naming it costs a
  line and is the only thing keeping an unproven claim from ageing into an
  assumed one. Give the `investigation` issue it was filed as.
- **Every issue this run filed or updated**, with its number (or Linear
  identifier) and labels, grouped as out of scope, abandoned, and follow-up.
  Any follow-up that could not be filed (no tracker, issues turned off, a
  tracker other than GitHub or Linear) is listed here in full instead
  (`~/.claude/skills/issues/references/issues.md` §2).

Then close the run out — the four steps in "Closing a run" in `../SKILL.md`,
performed in the **main checkout** (which is where `$RUN_DIR` lives — never
the worktree):

1. Retire the plan: delete `$RUN_DIR/improvement-plan.md`. Where it was
   tracked, its `git rm` belongs in **Step 3's PR** — so do that while the
   worktree still exists, not here.
2. Remove the worktree and its branch (usually already done by `/merge-push`
   in Step 3 — confirm rather than assume, and never remove one holding
   unmerged commits).
3. Set `phase: complete` in `$RUN_DIR/run.yaml`.
4. `rm -f .engineering-team/current.txt`.

Do all four. They are belt and braces on purpose: clearing the pointer is the step
most likely to be skipped, because by now the interesting work is done and the
summary is written. `phase: complete` is what makes a skipped step harmless —
the next invocation reads it, sees the run is finished, and starts fresh instead
of resuming a closed run. That failure is not hypothetical: a repo audited while
writing this had `current.txt` still naming a run that had finished, so the next
session would have "resumed" it.

Do NOT mark the run complete when it ends early (partial cycle, a pause still
outstanding, or any lane unmerged) — leave `phase:` where it is and leave the
pointer in place. That is what lets a later session resume.

### Step 5: Next-unit handoff (when iterating through a plan)

This step fires when the user is executing **work units from a multi-unit plan** —
e.g. a tier plan, a roadmap, or a refactor plan with W1, W2, W3... — and there is
a clearly identifiable *next* unit. Skip this step for one-shot evaluations,
discussions, or open-ended improvements where there is no "next unit" to hand off.

**Trigger conditions (all must hold):**
1. The work just completed was scoped to a specific work unit (or contiguous
   units) of a persistent plan in `docs/`.
2. The plan has a next work unit that the user is likely to want done.
3. The user has not already indicated they're stopping for the day or moving
   to unrelated work.

**What to do, automatically — do not wait for the user to ask:**

#### 5a. Assess fresh-session vs continue

Make a deliberate call about whether the next unit should be done in **this**
session or a **fresh** one. State the recommendation and the reasoning to the
user. Be honest — if it's a close call, say so.

**Lean toward continue when:**
- The next unit is in the same module, layer, or pattern as what just shipped
  (e.g. REST routes → MCP tools that mirror them, repository → service that
  calls it).
- The mental model just used is directly load-bearing for the next unit
  (response shapes, recently-decided contracts, fresh dedup logic that the
  next unit reuses).
- Plan-drift patterns or gotchas just discovered are still warm and would
  speed up the next unit's reconnaissance.
- The session is still in its productive window — context is rich but not
  bloated, and the cache is hot.

**Lean toward fresh when:**
- The next unit is in a different module/layer/surface (data plane → CLI,
  backend → frontend, code → docs) — accumulated context becomes dead weight.
- The next unit requires reading a substantially different set of files than
  what's already in context.
- The next unit changes character (e.g. first unit that needs live
  credentials, first unit that touches production data, first unit with a
  user-visible UI to verify) — worth being deliberate with clear scope.
- The session is long enough that reasoning is degrading or the transcript
  is unwieldy.
- The next unit has a different "done" criterion than the cadence just
  established (e.g. "merged + CI green" → "deployed + smoke-tested").

When in doubt, recommend fresh. The cost of a fresh session with a good
prompt is low; the cost of carrying stale context into work it doesn't fit
is silent quality loss.

#### 5b. If recommending fresh — produce a copy-paste prompt

When recommending a fresh session, produce **a single distinct message**
containing the prompt the user can paste directly into the next session.
This is not a summary — it is the *input* to the next `/engineering-team`
invocation. Put the body in one fenced code block so the user can copy it
cleanly.

Before the prompt block, show the named session's terminal start command
from `/prompt` Step 5, or the fallback in `references/status-updates.md` §4.4
if `/prompt` is unavailable. Keep the command separate from the prompt and
don't run it. Starting the session from here is `/prompt` Step 4c's job,
and only when the user asked for it.

The prompt must be self-contained — fresh-session-Claude has no memory of
this conversation, only what the prompt says plus what it can read from
the codebase. Brief it like a smart colleague who just walked into the room.

**Required sections in the prompt** (omit any that genuinely don't apply):

1. **Header** — One sentence naming the work unit and the plan doc that
   defines it (with file path).
2. **State of the world** — Current commit hash on `main`, current test
   count, and a 2-3 sentence summary of what the pipeline / feature / system
   currently does end-to-end. What's wired up, what isn't.
3. **What this unit ships** — One paragraph or short list. The plan has the
   detail; this is the orientation.
4. **Pattern to mirror** — Reference the established cadence (worktree →
   doc → tests → code → suite + lint → journal → merge → push → CI watch →
   cleanup) so the next session doesn't relitigate process decisions.
5. **Recent journal entries to read for context** — Bullet list of the 2-4
   most relevant journal entries (with full paths). These are the onboarding
   pack — they encode the decisions, plan-drift patterns, and gotchas
   accumulated up to this point. Pick the ones that actually inform the
   *next* unit, not the ones nearest in time.
6. **Gotchas to watch for** — Carry forward any cross-unit patterns that
   would otherwise be re-discovered (recurring plan drift, schema
   constraints that keep biting, conventions that aren't in CLAUDE.md).
   When a pattern has happened N times in a row, say so explicitly —
   "this is now the third time" is a stronger signal than "watch for X."
7. **Open questions to think about before coding** — Things the unit's
   plan doesn't fully resolve, where the answer requires reading code that
   the previous session already has loaded but the new one doesn't. Phrase
   as questions, not directives — fresh-session-Claude should make the
   judgment call after reading the relevant code.
8. **Scope notes** — Any explicit out-of-scope items, credential / live-system
   warnings, or "don't bake X into this unit" guidance.
9. **Issue** — the run's tracking issue, filed now if there is none, with the
   instruction to update it at each milestone (`~/.claude/skills/issues/references/issues.md` §10).
   Post this hand-over on it as a milestone before producing the prompt.

**Tone:** the prompt is operational, not narrative. No lessons-learned
preamble; no "great work last session" framing; no instructions about
how to be a good agent. The new session will read the full skill on
invocation. The prompt's job is to load *this specific unit's* context,
nothing more.

**After producing the prompt message:** end the session naturally. Do not
keep working in the current session unless the user explicitly says to.

#### 5c. If recommending continue — proceed

If you recommended continuing, briefly state the next unit you'd start on
and confirm with the user before launching into it. The user may still
prefer to stop for the day or to switch tasks — recommendation is not
permission.

#### 5d. When there is no next unit — close out

If the trigger conditions for Step 5 do not hold (the plan has no further
work units, the user has stopped for the day, or this run was a one-shot
that did not consume a multi-unit plan), do **not** produce a next-session
prompt. State plainly in the summary that the plan is exhausted and the
cycle is complete.

#### 5e. When user input is needed mid-run — ask and wait

If wrap-up hits a decision that genuinely needs user input (e.g. a merge
conflict resolution with real alternatives, a failing CI fix that changes
scope), stop, ask the user directly, and wait for the answer. Leave the
worktree intact while the question is outstanding so the work can resume
where it left off.

### Simple Wrap-Up (no worktree, no merge needed)

Use this path **only when a worktree was impossible**: a non-git project, or a repo where the
user declined `git init`. Evaluation-only runs are *not* on this path — they work in a worktree
like everything else (see "Always work in a worktree" in `../SKILL.md`) and they never reach
Phase 4 at all; they close themselves at the end of Phase 1 via "Closing a run" in `../SKILL.md`.

0. **Show it running locally first**, as Step 0 above says, when the change is user-visible.
1. **If this is a git repo:** Run the `/done` skill normally (it handles tests, lint, security scan,
   code review, docs, journal, commit, and the PR). Adapt it to the project type as described above.
2. **If this is NOT a git repo:**
   - Tell the user where the output files are (evaluation report, plan, etc.).
   - Ask if they'd like to initialize git and commit the results.
3. **Summary:** Present what was done and where the output files are. If the
   cycle is complete, close the run — "Closing a run" in `../SKILL.md`. There is
   no worktree to remove on this path, so that is `phase: complete` in
   `run.yaml` and `rm -f .engineering-team/current.txt`.
