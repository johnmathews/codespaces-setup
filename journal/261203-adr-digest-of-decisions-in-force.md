# Every ADR log gets a digest of the decisions in force

> Purpose
>
> Why the engineering-team skill now makes every project keep `docs/adr/in-force.md`, what changed in the skill, and the `/sync-skills` merge bug found while shipping it.

## 1. Why

On Horizons, "what is decided now?" meant following supersession chains across 362 ADRs, and agents got it wrong. A session on 2026-12-02 wrote `docs/adr/in-force.md`: the decisions in force by topic, each naming the ADRs that hold it and the ones it replaced. A `docs-check` gate fails when an ADR is missing from it, listed twice, or cited with no file. The user wanted that to be the normal way every project using the skill documents ADRs.

## 2. Decisions (the user's, 2026-12-03)

- **The digest starts with the first ADR.** Kept up one ADR at a time it costs a line per PR; writing one for a long log took Horizons a whole session.
- **The skill ships a portable checker** that projects copy into CI, rather than describing the gate in prose only.

## 3. What changed

1. `references/documentation-model.md` §1.3 is the rule's home: the digest's shape (topic bullets plus one accounting line per status), authoritative for nothing, read first, updated in the same PR as a new ADR, kept current by a gate because a stamp cannot work in `docs/adr/`, and an ADR accepted once its decision is built. The authority order lists it as overriding nothing.
2. `scripts/check_adr_digest.py`: stdlib only. Its four failures are D1 to D4: no digest, an ADR on no status line, an ADR on two, a number with no file. A year such as 2026 is never read as an ADR. Ten selftest cases, run in CI. It passes on Horizons' digest and goes red when one number is removed from a copy.
3. `references/worktree.md` adds it to the documentation gates. Phases 1 to 4 apply it: Phase 1 measures it, Phase 2 plans a missing digest as its own unit, Phase 3 and Phase 4 check a new ADR updates it. `rule-ownership.md` maps the rule.

## 4. The sync bug

The first sync (PR #125) merged, then reported "the merge failed" and recorded no base. `gh pr merge --delete-branch` also deletes the local branch, which the sync's worktree has checked out, so gh exits non-zero after the merge has landed. The same failure is known on another repo from worktrees. The base was recorded by hand. `sync-skills.sh` now merges without `--delete-branch`, deletes the remote branch with `git push --delete`, and on a non-zero exit carries on only if the PR reads `MERGED`. Case 9 of `tests/sync-skills/run.sh` covers both outcomes.
