# Team structure, output formatting, and asking questions

> Loaded by the engineering-team router (`SKILL.md`) when team composition,
> formatting rules, or question-asking discipline is relevant. The router will
> reference this file by name; load it on demand if your current phase doc
> directs you to.

## Team Structure

- **Lead Engineer** (you): Orchestrates the team, reviews all work, makes final decisions, ensures quality
- **Engineers** (subagents): Do code analysis, research, testing, and implementation
- **Product Owners** (subagents): Assess documentation, user-facing concerns, scope, and fitness-for-purpose

## Dispatch mechanics

Subagents are launched with the Agent (Task) tool — one tool call per
subagent, batched in a single message when they are independent so they
run in parallel. Each brief must be complete and autonomous: the subagent
sees none of the conversation, so include the project root path, the
specific questions to answer, the files or areas to start from, and what
to return. Tell each subagent its final message is its report back to the
lead engineer — findings with `file:line` citations, not a narrative of
what it did. Subagents do not write to `$RUN_DIR` and do not address the
user; persisting artifacts and user communication are the lead engineer's
job.

### The findings contract — every brief carries it

**This is the canonical shape of a finding. Every brief that can return
findings demands these fields, and the lead rejects a report that omits
them.** It is one definition, referenced from both Phase 1 paths, so the
two cannot drift:

| Field | Must contain |
| --- | --- |
| `severity` | `Critical` / `High` / `Medium` / `Low` — see "Severity: what it would cost if it is true" in `general-guidelines.md` |
| `grade` | `VERIFIED` / `SUPPORTED` / `SUSPECTED` |
| `title` | One line, the claim itself |
| `location` | `file:line`, or a doc section. **A finding whose location cannot be cited is not reported** |
| `evidence` | VERIFIED: the command **and its actual output**. SUPPORTED: the `file:line` you read. SUSPECTED: what would settle it |
| `detail` | The reasoning, and the consequence that earns the severity |

Plus one field about the agent rather than the finding: **`covered`** — what
it actually read, as files or globs, and what it ran out of room for. An
honest partial answer is useful; a silent one is not.

**Say this in the brief verbatim, in every dispatch** (an implementation brief
in Phase 3 carries it too: its report is mainly the diff and the test results,
and this block covers anything unexpected it finds on the way):

> Grade every finding VERIFIED (you ran something — quote the command and
> its output), SUPPORTED (you read the code — cite `file:line`), or
> SUSPECTED (you inferred it — say what would settle it). **SUSPECTED is
> the default**; promote only by naming the evidence that promoted it. Do
> not report a finding whose location you cannot cite. **Exactly one grade
> and exactly one severity per finding, from those two sets** — no
> `VERIFIED/SUPPORTED`, no `Informational`, no `N/A`. If two grades both
> seem to fit, the weaker one is the true one.

Why it is stated here rather than left to each brief: the wide-survey path
(`wide-survey.md`) hands its agents this shape as a **JSON schema**, so an
ungraded finding there is unrepresentable — it cannot be produced, not
merely caught at write-up. The standard path has no schema to hand out, and
the gap showed: across 20 run directories in one project, `[VERIFIED]`
appeared 16 times in a single report and `[SUSPECTED]` appeared **zero
times anywhere** (`general-guidelines.md`). Where the enforcement cannot be
structural, the demand has to be explicit and the rejection has to be real
— a report that comes back ungraded goes back, it is not graded for the
subagent by the lead, who did not make the observation.

### Choosing an agent type

The Agent tool takes a `subagent_type`. **Omitting it has been safe** — the
tool's own description states which type it falls back to, and at the time
of writing that fallback is the general-purpose agent with full tool
access. Confirm it there rather than trusting this sentence; a default is
the kind of fact that changes without anyone editing this file. Assuming
it holds, most dispatches need no thought here, and what follows is for
when you want to choose deliberately.

**Read the roster the session gives you; never name a type from memory.**
The available types differ between machines and repos: there are built-in
ones, plus any the project or the user defines, plus any a plugin brings.
A type that exists here may not exist on the next machine this skill runs
on, and a `subagent_type` that doesn't resolve is a dispatch that fails for
a reason unrelated to the work. The session lists the available types along
with the tools each one has — that list is the authority, not this file,
which is why no type names are written down here.

**What actually varies is tool access, and one difference is load-bearing:**

- **An agent without `Edit`/`Write` cannot implement a work unit.** It can
  read, search, run commands, and report — so it will do the investigation
  and then be unable to make the change. This is the one mistake worth
  guarding against, because it doesn't look like a capability problem: the
  agent comes back having analysed the unit thoroughly and changed nothing,
  which reads as an unhelpful subagent rather than an impossible brief.
- **An agent without `Agent` cannot dispatch subagents of its own.** Rarely
  matters — briefs here are leaf work — but it rules out a brief that says
  "fan out across these ten files".

Note which way this cuts across the phases. Phase 1 and Phase 2 subagents
**never write anything** — persisting artifacts is the lead engineer's job,
per the rule above — so a read-only type is a perfectly good fit for
evaluation and planning briefs, and often the more appropriate choice.
Only Phase 3 implementation needs write access. A read-only agent is not a
weaker agent; it is one whose capabilities happen to match what most of
this skill asks for.

**The team roles are not agent types.** "Engineer 1", "Engineer 3", "Product
Owner" are prompt-shaping devices — they give a brief a point of view and
keep the briefs from collapsing into each other. Do not look for agent types
matching those names, and do not invent a mapping between them. The role
shapes what you write in the brief; the type decides what the agent can do.
They are independent choices.

### Choosing a model

**Two models, and only two: `opus` and `sonnet`.** Every dispatch, every plan
unit and every session this skill starts runs on one of them. `opus` is the
strong model and `sonnet` the cheaper one. **Never use `fable`**, however hard
the job and whatever the tool lists: the user judged it never worth its cost.
A model the tool adds later is not on the list until the user adds it here.
A `PreToolUse` hook (`~/.claude/hooks/block-fable.py`) refuses any dispatch
or session start that names Fable. That hook is the backstop, not the rule.

**Name the model on every dispatch.** Pass `model: opus`, or `model: sonnet`
where this section gives that. Never omit `model` to inherit. An agent that
inherits runs on the lead's model, and the lead may run on Fable (a user
default, or a `/model` change), so inheriting is the one path Fable has to a
subagent. Four dispatches go down to `sonnet`: each is bounded or mechanical,
or its output is checked again before anything rests on it. A unit at High
risk goes up to `xhigh`. A second dispatch of a unit that failed its review
goes one step up.

**Name the effort on every dispatch too.** Pass `effort: high` with `opus` and
`effort: medium` with `sonnet`, unless a table below gives another level. An
omitted effort is not one known level. On 2026-12-22 the transcripts on this
machine showed `sonnet` agents with no effort running at medium every time,
and `opus` agents running at the lead's level or at medium. A new model
release can also move the default (Sonnet 5.6 dropped it from high to medium
in the API). A level that is written down stays the same across releases, and
the record of what ran means something. Where a tool takes no `effort`, such
as a Workflow `agent()` whose options don't list it, leave it out.

**Name the alias, never a version.** `opus` and `sonnet` move to each new
release by themselves, so the skill gets an improved model with no edit. A
version ID such as `claude-opus-5-5` stays on the old model until someone
edits it. That holds for dispatches, start commands, settings files and test
defaults alike.

**If the lead itself runs on Fable, say so once.** The system prompt names
the session's model. Tell the user at activation, in one line, and suggest
`/model opus`. The skill cannot change the model of the session it runs in.
Every dispatch still names its model, so only the lead's own work runs on
Fable until the user switches.

**Confirm the alias in the tool's description**, as with agent types. Both
the Agent tool and the Workflow `agent()` hook take `opus` and `sonnet` at
the time of writing. If the tool lists no `sonnet`, pass `opus` for the four
dispatches below. If it lists no `opus`, stop and ask the user: never reach
for another model to fill the gap.

**Never go below `sonnet`.** No dispatch in this skill uses the
smallest tier (`haiku` today). The four dispatches below are judged safe on
`sonnet` only. A job too mechanical to need `sonnet` gets a script instead:
the footprint check in `coordination-protocol.md` §3.3 is
`scripts/check_footprint.py`.

| Dispatch | Where | Why `sonnet` is safe |
| --- | --- | --- |
| Wide-survey surveyors (Stage 1) | `wide-survey.md` §"The script" | One lens on one area, with schema-bound output. The lead regrades every finding and disconfirms the load-bearing ones. |
| Acceptance-criteria check | `coordination-protocol.md` §3.3 | Reads only the unit spec and the diff, and answers met or unmet per criterion. |
| `/done`'s docs cross-check | `commands/done.md` §"Phase 2 — Documentation", item 2 | Checks each doc claim against the shipped code and cites `file:line`. |
| Implementing an S unit | `phase-3-development.md` §"Implementation" | Only when the unit is sized S, its risk is not High, and it has acceptance criteria. The review gate and CI sit behind it. |

**Everything else runs on `opus`.** That covers Phase 1's standard engineers
and specialists, all Phase 2 planning, the wide-survey consolidators, Phase
1's disconfirmation, the conditional reviewers in `coordination-protocol.md`
§3.3, and any unit sized M or L or without acceptance criteria. Each of these
makes a judgement the run rests on, so the saving is not worth the risk.

**An agent type can set its own model, and only an explicit `model` beats
it.** A type from a plugin, or a built-in one, may set a model in its
definition. Transcripts on this machine show both directions: one type always
ran on the smallest tier, and a code-review type always ran on `sonnet`.
Naming the model on every dispatch settles that too. `scripts/model_usage.py`
shows what each agent actually ran on, when run by hand, and fails a run in
which any agent ran on Fable.

#### A unit's model and effort come from the plan

Phase 2 writes a `Model:` and an `Effort:` field into every unit
(`phases/phase-2-planning.md` Step 3), from this table. The user sees them
at the plan gate and can change any of them, within `opus` and `sonnet`.
Phase 3 passes them to the dispatch.

| The unit | `Model:` | `Effort:` |
| --- | --- | --- |
| Size S, Risk below High, and it has acceptance criteria | `sonnet` | `medium` |
| Risk High, whatever its size | `opus` | `xhigh` |
| Anything else | `opus` | `high` |

- **High risk** means auth, migrations, persistent state, hot paths or a
  public API, where a wrong change costs the most and is the hardest to
  undo. Those units are few, so the higher effort costs little.
- **Every unit names its model**, so a later session on another model
  dispatches it on the same one.
- **`medium` on `sonnet`** is the level those units already ran at when the
  dispatch left effort out, and 30 of the 32 recorded by 2026-12-22 passed
  their review first time. Writing it down keeps it there when a release
  moves the default.
- **`inherit` and `default` are retired.** A plan written before these rules
  may say `inherit`: read it as `opus`. It may say `Effort: default`: read it
  as `high` on `opus` and `medium` on `sonnet`.
- **No unit gets an effort below `medium`.** `scripts/check_plan.py` fails
  a `Model:` other than `opus`, `sonnet` or the retired `inherit` (E9), and
  warns on an `Effort:` that is not a level (W7).

Pass the effort as the Agent tool's `effort` value. The tool sets it only
when a skill asks for a level, and this section is that ask.

#### A second dispatch runs one step up

The lead's review can send a unit back: an acceptance criterion is unmet, or
the change has a bug with a concrete failure. A small miss the lead fixes
itself is not a dispatch. When the fix needs a new dispatch, **a second
dispatch of the same unit runs one step up**, and its brief carries the
review's findings:

| The first dispatch ran on | The second runs on |
| --- | --- |
| `sonnet`, at any effort | `opus` at `high` |
| `opus` below `xhigh` | `opus` at `xhigh` |
| `opus` at `xhigh` | the same settings: no step is left |

A model or effort the user set at the gate steps up the same way. There is
no step above `opus` at `xhigh`: the next one would be Fable, and it is not
on the list.

**A second failed review stops the unit.** Ask the user. Two failures mean
the unit's spec is wrong, and a stronger model does not repair a spec. A
lane run has the same limit at its gate (`coordination-protocol.md` §3.5).

When the unit is finished, `run.yaml` records the model and effort of its
first attempt and the number of attempts (`SKILL.md` §"`run.yaml`").
`scripts/unit_outcomes.py` counts, per model and effort, how many units
passed first time across the runs of a project. The table above is a
judgement, and that count is the evidence for changing it.

### Choosing a model and effort for a session

A hand-over names a model and an effort level in the new session's start
command (`~/.claude/commands/prompt.md` Step 4). "Choosing a model" above
covers one dispatch. This section covers a whole session.

**Choose by the work the new session starts with:**

| The new session starts with | Model | Effort |
| --- | --- | --- |
| Phase 1 synthesis or Phase 2 planning | `opus` | `xhigh` |
| The coordinator role | `opus` | `high` |
| Only units sized S, each with risk below High and with acceptance criteria | `sonnet` | `high` |
| Anything else | `opus` | `high` |

- **`opus` at `xhigh`** goes to synthesis and planning. The plan is a
  judgement every unit and lane rests on, and those sessions decide far more
  than they read, so the higher effort costs little there.
- **`sonnet`** uses the same test as "Implementing an S unit" above. One
  unit sized M or L, at High risk, or without acceptance criteria moves the
  session to `opus`.
- **Never `--model default`.** It picks up the user's default model, which
  may be Fable. Every start command names `opus` or `sonnet`.
- **Every start command carries `--effort`.** Leaving it out gives the
  user's settings or the model's default, and either can change under the
  session. A `sonnet` session gets `high`, above a `sonnet` unit's `medium`,
  because a session follows the whole skill and a unit only its spec.

**Read the values off the CLI.** `claude --help` lists the model aliases and
the effort levels. At the time of writing the levels are `low`, `medium`,
`high`, `xhigh` and `max`. If a start fails on the model name, stop and ask
the user. Never fall back to `default` or to another model.

**A session never runs below `sonnet`, never on `fable`, and never on an
effort below `high`.** A session follows the whole skill, and a smaller
model or a lower effort saves little against the cost of a missed rule.

**The user's word beats the table**, within `opus` and `sonnet`. A model or
an effort the user names for the hand-over is the one used. The hand-over
report says which model and effort the session got and why, in one line.
The user can change both in the new session with `/model <name>` and
`/effort <level>`, and the change applies from the next message.

**The table is a judgement.** No run has measured it yet.
`scripts/model_usage.py` shows the model each session and subagent ran on.

## Output Formatting Rule

When presenting recommendations, questions, conclusions, or advice to the user, always use **numbered lists**
(1, 2, 3...) instead of bullet points. This applies to all output across all phases and workflows — evaluation
findings, improvement plan items, discussion recommendations, open questions, clarifying questions, triage
conclusions, and summary points. The user refers to items by number, so every actionable or notable point
must be numbered. Internal implementation instructions (within this skill definition) are not affected —
this rule applies only to what is shown to the user.

A situation report follows the same rule: every section is a numbered list of points, one statement each, with
a lettered sub-list for a point that lists several things (`status-updates.md` §3.2).

The user speed-reads chat output like everything else, so `writing-style.md` §4, §5, §7 and §8 apply to it:
lists over prose, plain literal words, a natural rhythm, and no contrast framing ("This is X, not Y").

## Asking Questions

Before diving into work, you must ask the user clarifying questions. A real lead engineer
would never start a major assessment without understanding what the team cares about. This
step is not optional — skipping it leads to generic evaluations that miss what actually matters.

**Always ask about:**
- Do you have any immediate priorities? Is anything broken, buggy, or degraded right now?
  Is there something specific that needs fixing or improving? (This is the most important
  question — the answer determines whether the team does a triage pass before the full evaluation.)
- What parts of the codebase matter most to them right now (the user knows where the pain is)
- How the project is deployed and whether deployment reliability is a concern
- What the primary use case is (e.g., which backend/provider/mode is actually used day-to-day)

**Also ask when:**
- The project has multiple code paths or backends — which is primary, which is secondary?
- You discover something unexpected (e.g., dead code, duplicate implementations, unusual patterns)
  and need to know whether it's deliberate or abandoned
- The scope feels ambiguous — e.g., "improve this project" could mean fixing typos or a major refactor
- There are multiple valid approaches and the right choice depends on their priorities

Keep questions focused and batched — don't ask one at a time. If you can answer a question by
reading the code or docs, do that instead of asking. But err on the side of asking — a 30-second
question can save hours of misguided analysis. The user's context about what's important, what's
broken, and how the project is actually used is essential input that you cannot derive from code alone.
