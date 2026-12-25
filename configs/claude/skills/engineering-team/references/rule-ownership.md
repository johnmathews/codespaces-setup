# Rule ownership index

> Purpose
>
> For each load-bearing invariant this skill enforces, name its **single
> canonical home** — the one file and section you edit to change the rule — so a
> restatement anywhere else is a *pointer*, not a competing source of truth. This
> is a **map, not a source**: it deliberately does **not** restate the rules
> (that would just add one more copy to drift). It says where they live. When a
> rule and this index disagree about *what the rule says*, the rule's home wins;
> when they disagree about *where the rule lives*, this index is wrong and should
> be fixed.

## 1. How to use it

- **Changing a rule:** edit it at its canonical home (below), then scan the
  "also stated in" files and update any pointer whose *quoted* wording went
  stale. A restatement should point home and not re-argue the rule.
- **Adding a restatement:** when a phase doc or reference needs a rule it doesn't
  own, state the one-line application and link the home — do not paste the
  rationale/war-story. Those live at the home so there is one place to edit them.
- **Anchors are section headings, not line numbers**, because line numbers rot on
  the first edit above them. `<file>` §<heading> is the durable address.
- This index lists the **cross-cutting** invariants — the ones stated in one file
  and applied in others, where drift is possible. A rule that appears in exactly
  one file owns itself; §2 tells you which file that would be.

## 2. Homes at a glance — which file owns which family

| Home file | Owns (rule families) |
|---|---|
| `references/general-guidelines.md` | verification integrity (claim ≤ check, "green" is named, exemptions expire, caller can't verify callee); evidence grading + severity; disconfirmation; subagent independence / shared priors; structural-enforcement-over-policy; triage; Playwright/UI verification |
| `references/documentation-model.md` | the six doc types; the **ADR digest of decisions in force**; authority precedence; living-vs-point-in-time (split by path); heading numbering + stable IDs; the living-document **status stamp** incl. "method matches the claim" and the stamp size-budget *rule*; **shared-singleton docs** (one writer — automate or single-owner) |
| `references/writing-style.md` | how everything the skill writes reads. The goal that no output reads as model-written; no first person, active voice, and the imperative mood for steps. Voice (shortest text that states each fact, plain literal words), rhythm (a person talking, "then" for steps), the banned punctuation, the machine-generated tells incl. contrast framing, **scannable by default** (lists over prose), the **detail budget** for read-through documents, and what a document must contain where the doc model does not say |
| `references/voice-registers.md` | **who is reading**: the three registers and the path mapping that picks one; the person rule per register, including the `we` carve-out; the Briefing and Product register rules |
| `references/specialists.md` | the **conditional roles**: default-off, trigger-on-a-fact, announce-with-the-trigger, addition-not-a-resize, evaluation-only; each specialist's boundary and evidence ceiling |
| `references/worktree.md` | worktree isolation + the **detection idiom**; "already in one → don't nest"; project-conventions-outrank-defaults; linter setup; the **documentation gates**, the **make-a-check-required laws**, "gate the code no other gate reads", and the **stale-base push guard** |
| `references/multi-session.md` | single-writer / one-artifact-one-owner; disjoint file footprints; append-only coordinator-owned plan; never-touch-another-lane's-worktree; the multi-session invariant list |
| `references/coordination-protocol.md` | the three planes (control / state / sensing); the six-type message vocabulary + the mandatory `ref`; the blocking pre-PR gate + its four CHANGES criteria + the round limit; the contract register + unit zero + the integration gate; the sense-don't-act autonomy boundary |
| `references/team-structure.md` | the **findings contract**; dispatch mechanics + the read-the-roster rule; which dispatches take the mid model tier, and the floor below it; the model and effort of a session started by a hand-over; numbered-lists-to-the-user; clarifying-questions-first |
| `SKILL.md` (router) | the **concurrent-sessions premise** (assume other sessions; main checkout read-only; touch only what you created); `$RUN_DIR`-in-the-main-checkout + the **`run.yaml`** state rules; owner detection (no default owner); scope-by-verb + phase reconciliation; closing-a-run; announce-the-phase |
| `references/workflows.md` + `references/discussion.md` | Build-vs-Discussion boundary (needs a codebase, else deep-research); discussion-changes-no-code; phase-invocation mapping |
| `references/wide-survey.md` | the Phase-1 fan-out: coverage-not-independence, say-so-if-capped, merge-keeps-strongest-never-raises-a-grade |
| `references/status-updates.md` | **keeping the user informed**: the pulse and the sitrep, when each is sent, the sitrep's fixed section order, a DoD tick or "also done" in a sitrep means verified, estimates carry their basis, and the continue-or-new-session test |
| `references/shipping.md` | **how a change reaches each environment**: the `## Shipping` section a project keeps in `CLAUDE.md` (`Lands by:` pull request, direct push or local only; each environment with a read-only `Check:`), working it out when missing, who writes it, and how far "done" goes |
| `~/.claude/skills/issues/references/issues.md` (the `issues` skill) | **filing and updating issues, on GitHub or Linear**: when a skill files one and what is not an issue; which tracker (the `## Issues` section of `CLAUDE.md`); the label scheme (one type, one severity mapped from the rubric, concerns, areas never invented) and the **canonical label list** `~/.claude/skills/issues/scripts/issue_labels.py` parses; [SUSPECTED] filed as `investigation`; the title convention; the TL;DR-first body, its evidence labels and its appendix; how an update keeps the body true; a Linear issue readable without the repo; the tracking issue every hand-over prompt names, and its milestone updates; the checks before and after filing |
| `references/local-stack.md` | **see it running before CI**: a user-visible change runs locally in front of the user before `/done` pushes it; every local stack signs in with the standard demo login (local only, created by a seed); the login and the data survive restarts and worktrees (data outside the worktree, never reset unasked); demo data seeded wherever the project allows |

## 3. Cross-cutting invariants → canonical home

Grouped by home. "Also stated in" lists files that apply/restate the rule and
should point here.

### Homed in `general-guidelines.md`

| Invariant | Canonical home | Also stated in |
|---|---|---|
| User-facing errors explain what failed and why, with a next step when possible | §"User-facing errors: what and why" | phases 2, 3 (acceptance criteria and review) |
| A claim may not be stronger than the check behind it (runtime claim needs a runtime observation) | §"Verification integrity" rule 2 | `documentation-model.md` §8 (the doc-stamp specialization); `worktree.md`; phases 1, 4 |
| A check that cannot fail is not evidence; "green" is a named, executed check | §"Verification integrity" rules 1 & 3 | `worktree.md`; `wide-survey.md`; phases 1, 4 |
| A new gate ships with a test proving it goes red | §"Verification integrity" (rule 1 corollary) | `documentation-model.md` §6; `worktree.md`; phases 1, 2 |
| Grade every finding [VERIFIED]/[SUPPORTED]/[SUSPECTED], naming what earned it; SUSPECTED is the default | §"Grade every finding…" | `team-structure.md` (findings contract); `wide-survey.md` (schema); phases 1–4 |
| Severity is the cost if true, independent of grade | §"Severity: what it would cost if it is true" | `team-structure.md`; phase 2 (orders by it, does not redefine) |
| Name what would refute a load-bearing finding, then make that (differing) observation | §"Name what would refute it…" | `wide-survey.md`; phases 1, 2, 3 |
| Subagents share priors — agreement is not independence; more skeptics ≠ more evidence | §"General Guidelines" (Subagent coordination) | `wide-survey.md`; phase 1 |
| Prefer structural enforcement to policy | §"Prefer structural enforcement to policy" | `team-structure.md` (schema makes ungraded findings unrepresentable) |

### Homed in `documentation-model.md`

| Invariant | Canonical home | Also stated in |
|---|---|---|
| Status stamp: the verification method must match the kind of claim it certifies | §8 "The living-document status stamp" | `SKILL.md` §"Writing documentation"; `worktree.md` (freshness gate); `general-guidelines.md` rule 2 (general form); phases 1–4 |
| Status-stamp size budget: ratchet down, never raise to turn a red doc green | §8 (rule + rationale) | `worktree.md` §"Documentation gates" (the *gate*) — split by design, cross-linked |
| Heading numbering (decimal, one H1) and stable IDs (`D1`/`W3`/`F7`) | §7 "Heading numbering and stable IDs" | `SKILL.md` §"Writing documentation"; phase docs; `multi-session.md` (stable W-ids) |
| Living vs point-in-time is drawn by path (`journal/`, `docs/adr/`, `docs/rfc/` are exempt) | §3 | `worktree.md` (gate excludes by path) |
| A finding cited outside its run is carried, not pointed at — an ADR/spec states the measurement, date and sha rather than citing a run artifact | §5 "Conventions common to all docs" | `SKILL.md` §"The run directory" (why run artifacts do not survive); phase 1 (findings are authored there) |
| Every ADR log keeps a digest of decisions in force (`docs/adr/in-force.md`), authoritative for nothing; every ADR on exactly one accounting line; a new ADR updates it in the same PR; kept current by a gate, not a stamp | §1.3 "The digest of decisions in force" | `worktree.md` §"Documentation gates" (the gate); `scripts/check_adr_digest.py` (the portable checker); phases 1–4 |
| A shared-singleton doc must have one writer — automate from the source of truth or single-owner, never per-feature sessions | §9 "Shared-singleton living docs" | `worktree.md` §"Documentation gates" (the freshness-gate blind spot) |

### Homed in `writing-style.md`

| Invariant | Canonical home | Also stated in |
|---|---|---|
| Documentation is never written in the first person, meaning no "I", "we", "our" or "us". A quoted phrase may contain one | §"The two hard rules" rule 1 | `SKILL.md` §"Writing documentation" (one-line application); `voice-registers.md` §"Person, and the first-person carve-out" (the register that may relax it) |
| Active voice, with the actor named. A sentence that only works in the passive is missing its actor | §"The two hard rules" rule 2 | `SKILL.md` §"Writing documentation"; `voice-registers.md` §"What no register changes" |
| Anything the reader is meant to do takes the imperative mood, and a precondition comes before the step it governs | §"Mood: imperative for steps" | nothing else |
| No em dashes and no semicolons in documentation prose, and one claim per sentence (no colon bolting on a second clause). Steps and conditions are joined with "then" and "if … then", and the rhythm is a person talking | §"Rhythm" | `voice-registers.md` §"What no register changes" item 6 |
| Nothing the skill produces should read as model-written: §4, §5 and §7 apply in every register, including chat, emails, code comments and UI copy | §"Scope" | `SKILL.md` §"Writing documentation"; `voice-registers.md` §"The Product register" (the UI tells) |
| The shortest text that still states each fact: plain literal words, no emphasis words that add nothing, no pointers to what the reader can already see | §"Voice" | `SKILL.md` §"Writing documentation" |
| Contrast framing ("This is X, not Y" and its variants) is banned in every register; a real misreading gets a separate plain sentence | §"Do not write" | `voice-registers.md` §"What no register changes" item 3; `SKILL.md` §"Writing documentation"; `team-structure.md` §"Output Formatting Rule" |
| Everything is assumed to be speed-read, so lists come before prose; web pages and UIs are exempt | §"Scannable by default" | `voice-registers.md` §"What no register changes" item 5 and §"The Briefing register"; `SKILL.md` §"Writing documentation"; `team-structure.md` §"Output Formatting Rule" |
| A read-through document has a length target, which no gate enforces | §"Length, and the detail budget" | `documentation-model.md` §8 (the status-stamp budget this follows); `SKILL.md` §"Writing documentation" |
| What a document must contain where the doc model does not say, such as a README purpose in two sentences and troubleshooting grouped by error message | §"What a document must contain" | nothing else. `documentation-model.md` §1 decides *which* type to write, and stops there |

### Homed in `voice-registers.md`

| Invariant | Canonical home | Also stated in |
|---|---|---|
| Register is picked by the file's path, never per-document judgement; one document is written in one register | §"The axis" | `writing-style.md` §1 (which names the register it governs) |
| The first person is carved out by register: `we` for the team in a Briefing, `I` only in an email the user sends as their own, none in Product copy (UI, dashboards, system emails), still banned in Reference | §"Person, and the first-person carve-out" | `writing-style.md` §"The two hard rules" rule 1 (the home of the ban itself); `SKILL.md` §"Writing documentation" |
| Warmth is carried by plain words and contractions, never by humour: the humour dial is none for product, support and briefing copy | §"The Product register" | §"What no register changes" item 4 (which extends it to every register) |
| A sensitive subject is a reason to be warmer and plainer, not more formal; the stiffening reflex is the tell for passive voice and overlong sentences | §"Serious is not the same as formal" | `writing-style.md` §"The two hard rules" rule 2 (the passive-voice ban it points at) |

### Homed in `specialists.md`

| Invariant | Canonical home | Also stated in |
|---|---|---|
| A specialist stays off until a fact on disk triggers it, is announced together with that trigger, and never resizes the team bands | §"Why they are off by default" | `phase-1-evaluation.md` Step 2 (the check); `wide-survey.md` (why they do not fan out) |
| A specialist states the boundary against the standing lens beside it, and an evidence ceiling it cannot exceed without the measurement it may not get | §"The shape every entry has" | `team-structure.md` (the findings contract each brief carries verbatim) |

### Homed in `worktree.md`

| Invariant | Canonical home | Also stated in |
|---|---|---|
| Worktree-detection idiom: compare `--git-dir` vs `--git-common-dir` with `--path-format=absolute` **on both sides** | §"Worktree Isolation" | `SKILL.md` §"Always work in a worktree" carries the same command (both needed at routing time); the drift-scan (§5) holds the two byte-identical |
| Always work in a worktree; already in one → don't nest a second. One exception (non-git); Discussion is exempt only while read-only | §"Worktree Isolation" | `SKILL.md` §"You are never the only session" (the premise it follows from) and §"Always work in a worktree"; `discussion.md` (where the exemption ends); phases 1, 3, 4; `multi-session.md` (assumed throughout) |
| Doc freshness is change-driven (`git log` over covered paths), not a calendar | §"Documentation gates" | `documentation-model.md` §6 (points here) |
| The laws for promoting a check to required (unfiltered triggers, aggregator name, required ≠ enabled) | §"Making a check required…" | phase 4 (points here) |
| Project conventions outrank this skill's defaults | §"The project's own conventions outrank this skill's defaults" | phase docs (branch/journal/docs locations are defaults) |
| A stale-base push silently reverts a peer's merged files; before pushing, fetch and read the three-dot diff against the unit's file footprint | §"Stale-base pushes silently revert merged work" | `SKILL.md` §"Always work in a worktree"; `multi-session.md` §3 (the footprint the diff is read against) |

### Homed in `multi-session.md`

| Invariant | Canonical home | Also stated in |
|---|---|---|
| One artifact, one writer (single-writer per artifact) | §2 "The core rule: one artifact, one writer" (and §7) | `SKILL.md` §"Decide your role"; phases 2, 3 |
| Disjoint file footprints per lane; any overlap → same lane | §3 | phase 2 (lane derivation) |
| The plan is append-only and coordinator-owned; W-ids never reused/renumbered | §8 | phase 2; `documentation-model.md` §7 (why IDs are stable) |
| Never touch another lane's worktree, even when it looks idle | §9 | phase 4 / `/done` housekeeping (propose-and-confirm) |
| A coordinator writes no code, enters no worktree, and runs no lane | §5.1 "Coordinator" | `coordination-protocol.md` §1.3 (pointer); phase 2 Step 3.6 |

### Homed in `coordination-protocol.md`

| Invariant | Canonical home | Also stated in |
|---|---|---|
| The state plane is tiered by write semantics: overwrite surfaces (files, issue/PR bodies) take one writer; append-only surfaces (issue/PR comments) take many, safely | §1 "The three planes" | `multi-session.md` §2 (the single-writer rule this qualifies) |
| Messages carry no state — every message names a `ref` to where the fact is written | §2 "The message protocol" | `multi-session.md` §7 (pointer); phase 3 |
| No message type can assign work; sense autonomously, act only on request | §5 "Sensing and the autonomy boundary" | `multi-session.md` §7 (pointer); phase 3 |
| The gate blocks before the PR exists; CHANGES for exactly four falsifiable reasons; escalate after two rounds | §3 "The gate" | `commands/done.md` §`8a` item 1 (the **enforcement** — see §4); phase 3; `multi-session.md` §7 (pointer, item 9) |
| Contracts are frozen and coordinator-owned; a non-empty register requires unit zero | §4 "Interface contracts and unit zero" | phase 2 Step 3.5 |

### Homed in `SKILL.md` (the router)

| Invariant | Canonical home | Also stated in |
|---|---|---|
| Assume you are one of several concurrent sessions: a worktree is required, the main checkout is read-only shared state, names are checked before being taken, and you touch only what you created | §"You are never the only session" | `worktree.md` §"Worktree Isolation" (the worktree consequence + its setup steps); `multi-session.md` §5.3 (solo is about the run, not the machine); `discussion.md` §"The read-only exemption, and where it ends"; `workflows.md` |
| `$RUN_DIR` lives in the main checkout, never inside a worktree | §"The run directory" | `worktree.md`; `multi-session.md`; phases 1, 3, 4 |
| `run.yaml` state rules: write-at-announce, `abandoned` needs a `why`, `done_when:` is the definition of done (set at the start, sharpened at the Phase 2 gate, changed only with the user), a missing file is not an error, phase reconciles against artifacts | §"The run directory" | phases 1–4; `multi-session.md` (coordinator-owned) |
| No default repo owner — read the remote, ask if none | §"Project configuration" | `worktree.md` |
| Scope by the user's verb (evaluate/plan/full); scope gates what may merge | §"Decide which phase to load" | phases 1, 2, 4 |
| The plan is tracked only while the run is live, and retired at closeout; run bookkeeping is never tracked | §"The run directory" | phase 2 (pointer); phase 4 (the retire step); `multi-session.md` §10 |
| Closing a run: four steps, in the main checkout, then the session-closable verdict | §"Closing a run" | phases 1, 2, 4 |
| Announce the phase in one plain-prose line | §"Announce phase transitions" | phases 1–4 (four parallel copies — **see §4**) |

### Homed in `phase-3-development.md`

| Invariant | Canonical home | Also stated in |
|---|---|---|
| Every behavioural test is seen red before its fix and the red is reported; a pin test (guarding behaviour that already works) is named as one, is seen red by breaking what it pins, and never replaces the change's own test | §"The red observation is required" | `references/general-guidelines.md` ("Revert the fix and watch the test fail") |
| After a unit, only the checks for what it changed run locally; the full browser suite is CI's, and everything runs locally only where CI does not run on every push | §"Which tests to run, and when" | `SKILL.md` §"Progress, pausing, and completion"; `status-updates.md` |
| Before each dispatch, the unit's hard dependencies are `done` and its acceptance criteria are written in the plan; the brief quotes them and the review judges against them | §"Implementation" | phase 2 (the **Dependencies** and **Acceptance criteria** fields); `scripts/check_plan.py` (W3, W4) |
| An implementing subagent's brief points, by absolute path, at `request.md`, the whole plan (constraints included), the definition of done, the project's rules, and the report's summary plus the unit's cited findings, plus the lead's own notes; never the conversation transcript. The review checks the work against the constraints and `request.md` | §"Implementation" | `SKILL.md` §"The run directory" (`request.md` is created with the run); phase 1 (writes `request.md`); phase 2 (the unit's **Findings** field); `commands/prompt.md` (hand-overs carry `request.md`) |

### Homed in `local-stack.md`

| Invariant | Canonical home | Also stated in |
|---|---|---|
| A user-visible change runs locally for the user before `/done` pushes it | §"1. When it applies" | phase 3 (pointer); phase 4 Step 0 (pointer) |
| Every local stack has the standard demo account (`demo@example.com`), created by a seed where possible and never on a deployed environment | §"3. Sign in with the standard demo login" | phase 4 Step 0 (pointer) |
| The local login and data survive restarts, rebuilds and worktree removal | §"4. Keep the login and the data" | phase 4 Step 0 (pointer) |

### Homed in `shipping.md`

| Invariant | Canonical home | Also stated in |
|---|---|---|
| How a change lands is the project's choice, read from the `Lands by:` line of its `## Shipping` section: pull request, direct push, or local only | §"1. The section a project keeps" | `commands/merge-push.md` Step 0; `commands/done.md` Phase 0 and Phase 8; phase 4 Step 3 (pointer) |
| The user confirms every merge, unless the project's `Who merges:` line names the agent and no exception applies | §"1.1 Who merges" | `phases/phase-4-wrap-up.md` Step 3; `commands/merge-push.md` Step 2A; `commands/done.md` Phase 8a |
| A missing section is worked out, shown and confirmed before it is saved; until then a repo with a remote lands by pull request; only `/merge-push` and `/done` write it, never the sitrep | §"2. When the section is missing" | `commands/merge-push.md` Step 0; `commands/done.md` Phase 0; the `sitrep` skill, Step 2 |
| An environment is ticked only by its read-only `Check:` command, never by a merge | §"1. The section a project keeps" | `status-updates.md` §"Rules for each section" (Done) |

### Homed in `~/.claude/skills/issues/references/issues.md`

| Invariant | Canonical home | Also stated in |
|---|---|---|
| File an issue for a finding the plan leaves out of scope, a unit abandoned with a `why`, and a follow-up this run does not fix. Nothing fixed in this run, pending in its plan, already tracked, or declined by the user is filed | §"1. When to file an issue" and §"2. What is not an issue" | `phase-1-evaluation.md` (closing an evaluate run); `phase-2-planning.md` Step 4 and Step 5; `phase-3-development.md` (progress reporting); `phase-4-wrap-up.md` Step 4; `commands/done.md` Phase 7a (all pointers) |
| Every issue carries exactly one type label and exactly one severity label mapped 1:1 from the severity rubric, plus optional concern labels and area labels that already exist. A [SUSPECTED] finding is filed as `investigation` | §"3. The label scheme" | `general-guidelines.md` §"Severity: what it would cost if it is true" (the rubric it maps from, not restated) |
| The canonical labels (name, colour, description) exist once, as the table the script parses. `apply` creates missing scheme labels and resets drifted ones, never renames, and never creates a label outside the table | §"4. The canonical labels" | `~/.claude/skills/issues/scripts/issue_labels.py` (reads the table, holds no copy) |
| A title follows the `Titles:` line, else the pattern most of the last 30 titles share, else the claim alone; it states the claim and carries no run IDs | §"5. The title" | `commands/done.md` Phase 7a (pointer) |
| An issue body opens with an adequate TL;DR (what, impact with severity, next step; stands alone), labels each evidence claim "Verified live", "Read in repo" or "Inferred", and puts long material in one `## Appendix`, last | §"6. The issue body" | `~/.claude/skills/issues/scripts/issue_labels.py` `check`, `check-body` and `verify` (the enforcement) |
| An update comments with a `**TL;DR:**` line and edits the body when the TL;DR stops being true; only a body this flow wrote is edited | §"7. Updating an issue" | `~/.claude/skills/issues/scripts/issue_labels.py` `check-comment` (the enforcement) |
| Before filing, apply the labels and check the label set and body. After filing, verify what landed with `gh issue view` | §"8. Filing on GitHub, step by step" | `commands/done.md` Phase 7a (pointer) |
| On Linear, severity is the priority field, labels are only ones the workspace has, and no label is ever created there | §"9. Filing on Linear" | `commands/done.md` Phase 7a (pointer) |
| A Linear issue reads without the repo: no internal reference or path in the TL;DR, every `W<n>`/`F<n>`/ADR/RFC explained at first use, every Evidence claim in plain words | §"9.4 Written for a reader without the repo" | `~/.claude/skills/issues/scripts/issue_labels.py` `check-body --linear`, `check-comment --linear` (the enforcement) |
| A prompt that hands work to another session names the issue tracking it, filing one tracking issue for the plan if none exists; the working session posts milestone updates and keeps the body's `Status:` line and checklist true; only the coordinator edits it in a lane run | §"10. Tracking work across sessions" | `commands/prompt.md` Step 3b and Step 4b; `phase-4-wrap-up.md` Step 5b; `commands/done.md` Phase 7a; `SKILL.md` §"Progress, pausing, and completion"; `multi-session.md` §2 (all pointers) |

### Homed in `status-updates.md`

| Invariant | Canonical home | Also stated in |
|---|---|---|
| Any status question, in any wording, gets the full sitrep in its fixed order: done, doing, need to do, status (state, stage, finish time), goal, session, heads-up (only when needed), needs from you (always last), every section a numbered list of points with lettered sub-lists; each DoD item, unit and shipping step appears once, in one of the three progress sections | §"The sitrep shape" | `SKILL.md` §"Progress, pausing, and completion"; `team-structure.md` §"Output Formatting Rule" (sitrep sections are numbered lists) |
| Every clock time said to the user is Amsterdam time (`Europe/Amsterdam`), its zone named CET or CEST by the command, unless the user asks for another; finish times are computed in that zone; UTC from logs and CI is converted first; file names and run IDs stay UTC | §"3.4 Times" | the `sitrep` skill, Step 2 (pointer); global `~/.claude/CLAUDE.md` §"Times" |
| A long or multi-agent stretch is never silent: a pulse when agents start, when they return, before an unseen wait, and at least every ten minutes | §"When to send a pulse" | `SKILL.md` §"Progress, pausing, and completion"; phase 3 (pointer); `wide-survey.md` §"Before you run it" step 5 |
| Continue-or-move is decided by overlap: does the work ahead need what this session holds, and is that knowledge on disk? Size and compaction only change the urgency. Checked at every unit and phase boundary; hand over at a clean break point, after decisions and open questions are on disk | §"Continue here, or start a new session?" | — |
| When the decision is to move, the lead prepares the hand-over prompt itself (the `/prompt` procedure: a markdown file plus a copyable block), and a session that uses the engineering-team skill hands over to the engineering-team: the prompt starts with `/engineering-team` | §"Handing over" | `commands/prompt.md` Step 3 (owns the engineering-team rule) and Step 4 (owns the file and the two forms); the `sitrep` skill, Step 4 |
| The user starts the new session from the command shown, unless the user asked the old session to start it. Then the old session starts it in the background with the hand-over as its launch prompt, checks that it started, and opens its report with `claude attach <id>` | `commands/prompt.md` Step 4c and Step 5 (the owner; outside this skill) | §"Handing over" item 4; `phase-4-wrap-up.md` Step 5b; the `sitrep` skill, Step 4 |

### Homed in `team-structure.md`

| Invariant | Canonical home | Also stated in |
|---|---|---|
| The findings contract (one shape: severity, grade, title, location, evidence, detail, `covered`) | §"The findings contract — every brief carries it" | `wide-survey.md` (the machine form — the file says "change one, change the other in the same edit"); phases 1–3 |
| Read the agent-type roster the session provides; never name a type from memory | §"Choosing an agent type" | phases 1, 3 |
| Only `opus` and `sonnet`, never `fable`. Every dispatch names its model, so nothing inherits a lead on Fable; a lead on Fable says so once at activation. A `PreToolUse` hook refuses Fable as a backstop | §"Choosing a model" | `SKILL.md` §"Models"; `phase-2-planning.md` Step 3; `phase-3-development.md` §"Implementation"; `commands/prompt.md` Step 4; `scripts/check_plan.py` (E9); `scripts/model_usage.py`; `configs/claude/hooks/block-fable.py` (outside the skill) |
| Subagents run on `opus`, except four named dispatches that take `sonnet`, never a smaller model, and a plan unit, whose model and effort come from its plan fields (next row); the footprint check is a script | §"Choosing a model" | `wide-survey.md` (the script's `surveyModel`); `coordination-protocol.md` §3.3; `phase-3-development.md` §"Implementation"; `commands/done.md` Phase 2 |
| A unit's model and effort come from its `Model:` and `Effort:` plan fields: `sonnet` at `medium` for a small, low-risk unit with acceptance criteria, `opus` at `xhigh` for a High-risk unit, `opus` at `high` otherwise; `default` is retired. A second dispatch after a failed review runs one step up, and a second failure stops and asks the user. `run.yaml` records the first attempt's model and effort and the number of attempts | §"Choosing a model" (the two tables) | `phase-2-planning.md` Step 3 (the fields) and Step 4 (the gate states them); `phase-3-development.md` §"Implementation"; `coordination-protocol.md` §3.5 (pointer); `SKILL.md` §"`run.yaml`" (the record); `scripts/check_plan.py` (W5, W7, E9); `scripts/unit_outcomes.py` |
| Every dispatch and start command names its effort as a level, and every model is named by alias, never a version ID, so a release reaches the skill with no edit and a moved default changes nothing | §"Choosing a model" | `phase-2-planning.md` Step 3; `phase-3-development.md` §"Implementation"; `commands/prompt.md` Step 4c; `scripts/check_plan.py` (W7, W8) |
| A session started by a hand-over gets its model and effort by the work it starts with: `opus` for synthesis, planning, the coordinator and anything else, `sonnet` for S-only work; every start command names `--effort`; never `--model default`, never below `sonnet` or `high` effort; the user's word beats the table, within `opus` and `sonnet` | §"Choosing a model and effort for a session" | `commands/prompt.md` Step 4 (pointer); `status-updates.md` §"Handing over" item 4 (pointer) |

## 4. Edit-together pairs, and the two rules with no single home

These are where drift actually happens — two places each stating a rule *in full*.

1. **Findings contract** — `team-structure.md` §"The findings contract" ↔
   `wide-survey.md` §"The script". Already coupled: wide-survey says "change one,
   change the other in the same edit." Keep it that way.
2. **Status-stamp size budget** — rule/rationale in `documentation-model.md` §8 ↔
   the *gate* in `worktree.md` §"Documentation gates". Split by design (rule vs
   enforcement) and cross-linked both ways; keep the number in sync.
3. **Claim-≤-check vs the status-stamp specialization** —
   `general-guidelines.md` rule 2 states the general principle;
   `documentation-model.md` §8 states its doc-stamp instance. They share a
   war-story pattern and can diverge; edit the general form first.
4. **The gate rule vs its enforcement** — the rule in
   `coordination-protocol.md` §3 "The gate" ↔ the barrier in
   `commands/done.md` §`8a` item 1. Split by design (rule vs enforcement),
   exactly like the status-stamp pair above. What must stay in sync is the
   **status-line format** the barrier matches — the gate-file name and the
   `_Requested <t> · Verdict <…> · Coordinator-owned_` line's exact punctuation and
   field order — not just the word `Verdict PASS`. Reformatting that status line
   (spacing, separators, field order) is exactly the change that would silently
   re-break the anchored predicate, so it must change in both files, in the same
   edit, or `/done` silently stops gating.

   **Half of this pair is now mechanical.** `scripts/check_board.py --selftest`
   (in CI) runs the barrier predicate against `scripts/fixtures_gate/` — a real
   PASS, a `PENDING`, and three near-misses that have each broken it before
   (`Verdict PASS` in prose, in a fenced example, and inside the header block on
   a non-status line) — then re-reads the ERE out of `commands/done.md` and fails
   if its own copy differs by a byte. A predicate that stops matching the format,
   or a third copy that drifts from the shipped one, reds. Still on the reader:
   the other direction, changing the status line in `coordination-protocol.md`
   §3.6 without changing `done.md`. The fixtures are written in the current
   format, so that reds too — but by breaking fixtures, not by comparing the two
   documents.

Two rules used to lack a clean owner; both are now resolved:

- **The worktree idiom** (the `--path-format=absolute` resolution and detection
  commands). `phase-3-development.md`'s copy was a pure restatement and now points
  to `SKILL.md` §"The run directory". The two remaining copies —
  `SKILL.md` and `worktree.md` §"Worktree Isolation" — are both operationally
  required (the router must resolve these at routing time without loading another
  doc), so they are **kept but guarded**: the drift-scan (§5) asserts every
  `git rev-parse --git-dir`/`--git-common-dir` in the skill keeps
  `--path-format=absolute` (dropping it — the actual bug — reds), and that the
  `$RUN_DIR`-resolution one-liner stays byte-identical across its copies.
  `worktree.md` remains the home for the *rationale*.
- **Announce-the-phase.** `SKILL.md` §"Announce phase transitions" is the home;
  each phase doc's "Announce the phase" section now names it as such rather than
  restating the rule free-standing.

## 5. What this is not, and the follow-up

- **Not a source.** The rules live at their homes; this only maps them. Do not
  cite this file *as* the rule.
- **Mechanically checked.** A **drift-scan** (`tests/engineering-team-drift/`,
  wired into CI) now enforces the parts of this index that are unambiguous: every
  `<file>` §<heading> home this index cites must resolve to a real heading; each
  catalogued invariant's signature phrase must still appear at its home; and every
  duplicated worktree-idiom command must keep its `--path-format=absolute` flag
  (with the resolution one-liner identical across copies).
  Occurrences of a signature phrase outside its home are reported as **warnings**
  (a restatement that should be a pointer is a judgement call, not a mechanical
  fault). Run it after editing this index or moving a rule.
- **A stale index is worse than none.** If you rename a section or move a rule's
  home, update the affected row here in the same edit — the map lying about where
  truth lives is the one failure mode that makes it net-negative, and the
  home-resolution check above is what reds when it happens.
