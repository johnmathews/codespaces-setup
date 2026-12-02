# Issue labels

**Status:** active. **Last updated:** 2026-12-02. **Last verified:** 2026-11-27 (`issue_labels.py --selftest`, `tests/issue-labels/run.py` (32 cases), and `check-body` on `codespaces-setup#112`, which fails as an old-shape body should; `apply --dry-run` against `johnmathews/home-server` 2026-11-08). **Covers:** `configs/claude/skills/issues/references/issues.md`, `configs/claude/skills/issues/scripts/issue_labels.py`, `tests/issue-labels/**`.

> Purpose
>
> How the skills and commands in `configs/claude/` file and update issues, on
> GitHub or Linear, with one label scheme and one body shape: where the rules are
> defined and how to apply them to a repo. The rules themselves live in the
> `issues` skill, which the engineering-team skill, `/done` and `/prompt` point to. This page says where they are and how the pieces fit.

## 1. Where things live

| Piece | Path | Role |
|---|---|---|
| The rules and the canonical label list | `configs/claude/skills/issues/references/issues.md` | The only definition. When to file, which tracker, what is not an issue, the label scheme, the 13 labels with colours and descriptions, the title, the body, updating, and the filing steps for GitHub and Linear |
| The script | `configs/claude/skills/issues/scripts/issue_labels.py` | Parses the table in `issues.md` and holds no copy of it. Applies the labels to a repo, checks a label set and body before and after filing, and checks an update comment |
| Its tests | `tests/issue-labels/` | End-to-end tests against a fake `gh`, run in CI |
| The skill | `configs/claude/skills/issues/SKILL.md` | Loads the rules for any request to file or update an issue, so a plain "file a ticket" gets them too, and reads the project's `## Issues` section |
| Pointers | phases 1 to 4 of the engineering-team skill, `commands/done.md` Phase 7a, `commands/prompt.md` | Say when to file and link `issues.md`. None of them restates a rule |

engineering-team's `references/rule-ownership.md` maps each rule to `issues.md`, and seven
drift-scan signatures fail CI if the core rules leave that file: the two label
counts, `investigation` for a [SUSPECTED] finding, the evidence labels, the
TL;DR-first body, the update rule, the Linear reader rule and the tracking
issue a hand-over prompt names.

## 2. The scheme in brief

Each issue carries one type label, one severity label, any concern labels, and
any area labels the repo already has:

- **Type:** `bug`, `enhancement`, `maintenance`, `investigation`,
  `documentation`, `dependencies`
- **Severity:** `severity: critical`, `severity: high`, `severity: medium`,
  `severity: low`, mapped 1:1 from the skill's severity rubric
- **Concern:** `security`, `reliability`, `performance`
- **Area:** the project's own labels, never invented

A [SUSPECTED] finding is filed as `investigation`. On Linear, severity maps to
the priority field, and only labels the workspace already has are used; the
skill never creates one there.

The names match `johnmathews/home-server`. Its severity descriptions were
rewritten from the rubric on 2026-11-08, and `security` moved to purple
(`#5319e7`) so it no longer looks like `severity: critical`.

## 3. The title and the body

- **Title:** a `Titles:` line in the project's `CLAUDE.md`, else the pattern
  most of the last 30 titles share (such as home-server's `Immich: ...`), else
  the claim alone.
- **Body:** `## TL;DR` first, 2 to 5 bullets that say what is wrong, the impact
  with severity, and the next step. Then `## Evidence`, each claim labelled
  "Verified live", "Read in repo" or "Inferred". Then an optional
  `## Appendix`, last, with `### A.1` subsections, and a one-line footer.
- **Updates:** a comment opens with a `**TL;DR:**` line. When it changes what
  the TL;DR says, the body is edited too. Only a body the flow wrote is edited.
- **On Linear:** a product owner without repo access must understand it. The
  TL;DR names no internal reference or file path; every `W<n>`, `F<n>`, ADR or
  RFC carries its meaning at first use, such as "W2 (retry failed exports)";
  every Evidence claim says what it means in plain words.
- **Tracking issues:** every prompt that hands work to another session (`/prompt`,
  a lane hand-off, Phase 4's next-unit prompt) names the issue that tracks the
  work, filing one for the whole plan if none exists. It has a `Status:` line in
  its TL;DR and a `## Plan` checklist, one plain-language line per unit. The
  session doing the work posts a milestone update when work starts, a unit is
  done or abandoned, it is blocked, a PR merges, and it ends. `issues.md` §10
  defines it.

A project's `CLAUDE.md` can hold an `## Issues` section with seven optional
lines: `Tracker:` (`GitHub`, the default, or `Linear`), `Team:` and `Project:`
for Linear, `Areas:` for area labels, `Labels:` for labels every issue carries,
`Titles:` for the title convention and `Links:` for how to link the repo's
issues. Any other line there is a project rule too. `issues.md` §1 defines them.

Two rules apply everywhere: ask before filing more than three issues at once
(§2), and comment on any issue that covers the work in hand at each milestone,
unasked (§10.3).

## 4. Applying the labels to a repo

Run the script from the repo's checkout, or pass `--repo <owner>/<name>`:

```bash
L=~/.claude/skills/issues/scripts/issue_labels.py
python3 $L list                     # the canonical labels
python3 $L apply --dry-run          # what would change, and nothing written
python3 $L apply                    # create missing labels, reset drifted ones
```

`apply` reads `gh label list`, then runs `gh label create --force` only for a
label that is missing or whose colour or description differs. A second run
makes no changes. It keeps the repo's spelling of a name, so it never renames,
and it never touches a label outside the scheme.

Filing an issue also uses `check` before `gh issue create` and `verify` after
it. Both check the labels and the body: the TL;DR first, labelled evidence, and
an appendix that is exactly `## Appendix` and last. An update uses
`check-comment`. On Linear, where the label checks do not apply, `check-body`
checks the body alone, `--type investigation` also requires an `Inferred:`
claim, and `--linear` adds the checks for a reader without the repo (also on
`check-comment`). A body with `## Plan` is checked as a tracking issue. `issues.md` §8 and §9 give the steps. `check` and `verify` take labels
as a comma list (`--labels`, `--expect`) or one at a time (`--label`,
`--expect-label`), and a name that holds a comma needs the one-at-a-time form.

## 5. Changing the scheme

1. Edit the table in `configs/claude/skills/issues/references/issues.md` §4. The script reads it directly.
2. Run `python3 configs/claude/skills/issues/scripts/issue_labels.py --selftest`
   and `python3 tests/issue-labels/run.py`. The selftest
   expects six type, four severity and three concern labels, so it needs
   updating with any change to those counts.
3. Ask before renaming a label. A changed name creates a new label beside the
   old one in every repo, and issues keep the old one.

Exit codes are 0 for clean, 1 for a failed check, and 2 for a usage, table or
`gh` error.
