#!/usr/bin/env python3
"""Link-check for the vendored slash commands' cross-references into the skill.

The `/done` and `/merge-push` commands (`configs/claude/commands/*.md`) reach into
the engineering-team skill by hardcoded path — e.g. `/done` cites
`references/documentation-model.md` (the six-type doc model) and both cite
`references/worktree.md`. Those files ship separately from the commands (the skill
tree vs `commands/`), so a rename or move inside the skill silently strands the
pointer: the command keeps telling every Codespace to read a file that no longer
exists, and nothing catches it. The skill's own rule-ownership drift-scan
(`tests/engineering-team-drift/`) guards references *within* the skill; its scope
stops at the skill boundary, so the commands' inbound links are unguarded. This is
that missing guard.

Paths into other vendored skills are checked too: any `~/.claude/skills/<name>/<path>`
in a command or a skill doc must resolve under `configs/claude/skills/<name>/`, which
is how engineering-team and the commands reach the `issues` skill.

Check (HARD = non-zero exit): every skill-relative path a command file names —
any `<subdir>/….md` whose first segment is a real top-level skill subdir, or a
bare `SKILL.md`, with or without the deployed `~/.claude/skills/engineering-team/`
prefix — must resolve to a real file under the skill tree.

Like the drift-scan, this lives at repo level (its value is editing these assets,
not using them) and is fully headless, so it runs the real check in CI. Stdlib only.

Usage:
    python3 check_command_links.py            # check the real commands; exit 1 on any dangling ref
    python3 check_command_links.py --selftest # prove the check catches a seeded dangling ref
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SKILL = REPO / "configs/claude/skills/engineering-team"
COMMANDS = REPO / "configs/claude/commands"
DEPLOYED_PREFIX = "~/.claude/skills/engineering-team/"


def skill_subdirs(skill: Path) -> list[str]:
    """Top-level subdirectories of the skill (references, templates, phases, scripts…).
    Discovered, not hardcoded, so a new skill subdir is link-checked automatically."""
    return sorted(p.name for p in skill.iterdir() if p.is_dir() and not p.name.startswith("."))


def ref_pattern(skill: Path) -> re.Pattern[str]:
    """Match a skill-relative path a command may cite: `<subdir>/….md` for a real
    skill subdir, or a bare `SKILL.md`, optionally carrying the deployed prefix.
    Anchoring on real subdir names keeps project docs (`docs/foo.md`) out — those
    aren't skill cross-references."""
    subdirs = "|".join(re.escape(d) for d in skill_subdirs(skill))
    return re.compile(
        r"(?:~/\.claude/skills/engineering-team/)?"
        r"((?:" + subdirs + r")/[A-Za-z0-9_./-]+\.md|SKILL\.md)"
    )


def extract_refs(text: str, pat: re.Pattern[str]) -> list[tuple[str, int]]:
    """Return (skill-relative path, lineno) for each skill file the text cites."""
    out: list[tuple[str, int]] = []
    for i, ln in enumerate(text.splitlines(), 1):
        for m in pat.finditer(ln):
            out.append((m.group(1), i))
    return out


# A path into any vendored skill by its deployed prefix, such as
# `~/.claude/skills/issues/references/issues.md`. The skill name picks the tree it
# must resolve under. Any extension counts, so a moved script is caught too.
DEPLOYED = re.compile(r"~/\.claude/skills/([a-z0-9-]+)/([A-Za-z0-9_./-]+\.[a-z]+)")


def check_deployed_refs(text: str, skills_root: Path, where: str,
                        skill: Path | None = None) -> tuple[list[str], str]:
    """Check every deployed-prefix reference in `text` against the vendored skill it
    names, and return the failures with the text those references masked out, so
    the bare engineering-team pattern does not read `references/x.md` inside
    `~/.claude/skills/<other>/references/x.md` as an engineering-team path. A path
    naming `skill`'s own name resolves under `skill`, wherever that tree sits."""
    failures: list[str] = []
    masked: list[str] = []
    for i, ln in enumerate(text.splitlines(), 1):
        for m in DEPLOYED.finditer(ln):
            name, rel = m.group(1), m.group(2).rstrip(".")
            tree = skill if skill is not None and name == skill.name else skills_root / name
            if not (tree / rel).is_file():
                failures.append(f"{where}:{i}: cross-reference `~/.claude/skills/{name}/{rel}` "
                                f"does not resolve under configs/claude/skills/{name}")
        masked.append(DEPLOYED.sub("", ln))
    return failures, "\n".join(masked)


def check_command_links(skill: Path, commands: Path) -> list[str]:
    """One HARD failure string per dangling cross-reference. Empty = all resolve."""
    pat = ref_pattern(skill)
    failures: list[str] = []
    for cmd in sorted(commands.glob("*.md")):
        prefixed, rest = check_deployed_refs(cmd.read_text(), skill.parent, cmd.name)
        failures += prefixed
        for rel, lineno in extract_refs(rest, pat):
            if not (skill / rel).is_file():
                failures.append(
                    f"{cmd.name}:{lineno}: cross-reference `{rel}` does not resolve "
                    f"under the skill ({DEPLOYED_PREFIX}{rel})"
                )
    return failures


# Vendored skills that point into each other by deployed path: `sitrep` reads
# engineering-team's status-update rules and its context_usage.py, and
# engineering-team reads the `issues` skill's rules and script. Only references
# carrying the full deployed prefix count: a bare `SKILL.md` in a skill means that
# skill's own file.
SKILLS_ROOT = REPO / "configs/claude/skills"


def check_skill_links(skill: Path, skills_root: Path) -> list[str]:
    """One HARD failure per deployed-prefix path, in any vendored skill doc, that
    does not resolve under the skill it names. Paths naming `skill` resolve under
    `skill` itself, so a test can point the check at a temporary skills root."""
    failures: list[str] = []
    for doc in sorted(skills_root.glob("*/**/*.md")):
        found, _ = check_deployed_refs(doc.read_text(), skills_root,
                                       doc.relative_to(skills_root).as_posix(), skill)
        failures += found
    return failures


def selftest() -> int:
    """Prove the check catches a dangling ref and passes a real one, against a
    temporary command dir so it never depends on the real commands' contents."""
    fails: list[str] = []

    def expect(cond: bool, msg: str) -> None:
        if not cond:
            fails.append(msg)

    pat = ref_pattern(SKILL)

    # A real skill file the commands actually cite must resolve.
    good = "See references/worktree.md and ~/.claude/skills/engineering-team/references/documentation-model.md"
    refs = extract_refs(good, pat)
    expect({r for r, _ in refs} == {"references/worktree.md", "references/documentation-model.md"},
           f"extractor missed/added refs: {refs}")
    expect(all((SKILL / r).is_file() for r, _ in refs), "real refs did not resolve")

    # A dangling ref must be caught; a project doc that isn't a skill path must be ignored.
    bad = "Read references/does-not-exist.md for details. Also see docs/roadmap.md."
    bad_refs = extract_refs(bad, pat)
    expect({r for r, _ in bad_refs} == {"references/does-not-exist.md"},
           f"extractor should match only the skill path, got: {bad_refs}")
    expect(not (SKILL / "references/does-not-exist.md").is_file(), "seed file unexpectedly exists")

    # End-to-end: a temp command with a dangling ref reds; the real commands are clean.
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "bogus.md").write_text("Read references/does-not-exist.md now.\n")
        expect(bool(check_command_links(SKILL, Path(td))), "end-to-end dangling ref not caught")
    # A deployed path into another vendored skill resolves under that skill, and its
    # `references/...` tail is not misread as an engineering-team path.
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "skills"
        (root / "engineering-team" / "references").mkdir(parents=True)
        (root / "issues" / "references").mkdir(parents=True)
        (root / "issues" / "references" / "issues.md").write_text("x\n")
        cmds = Path(td) / "commands"
        cmds.mkdir()
        (cmds / "ok.md").write_text("Read ~/.claude/skills/issues/references/issues.md.\n")
        expect(not check_command_links(root / "engineering-team", cmds),
               "a resolving other-skill path was false-flagged")
        (cmds / "ok.md").write_text("Read ~/.claude/skills/issues/references/gone.md.\n")
        expect(bool(check_command_links(root / "engineering-team", cmds)),
               "a dangling other-skill path was not caught")
    expect(not check_command_links(SKILL, COMMANDS),
           f"real commands have dangling refs: {check_command_links(SKILL, COMMANDS)}")

    # Other skills: a prefixed dangling ref (any extension) reds; a resolving one and
    # a bare SKILL.md (the other skill's own file) pass; the real skills are clean.
    with tempfile.TemporaryDirectory() as td:
        other = Path(td) / "other"
        other.mkdir()
        (other / "SKILL.md").write_text(
            "Read SKILL.md, then ~/.claude/skills/engineering-team/references/worktree.md.\n")
        expect(not check_skill_links(SKILL, Path(td)), "resolving skill ref false-flagged")
        (other / "SKILL.md").write_text(
            "Run ~/.claude/skills/engineering-team/scripts/gone.py now.\n")
        expect(bool(check_skill_links(SKILL, Path(td))), "dangling skill ref not caught")
    expect(not check_skill_links(SKILL, SKILLS_ROOT),
           f"real skills have dangling refs: {check_skill_links(SKILL, SKILLS_ROOT)}")

    if fails:
        print("COMMAND-LINK SELFTEST FAILED:", file=sys.stderr)
        for f in fails:
            print(f"  - {f}", file=sys.stderr)
        return 1
    print("command-link selftest OK (dangling ref seeded red, real refs resolve)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true",
                    help="seed a dangling reference and prove detection")
    args = ap.parse_args()
    if args.selftest:
        return selftest()

    failures = check_command_links(SKILL, COMMANDS) + check_skill_links(SKILL, SKILLS_ROOT)
    for f in failures:
        print(f"[FAIL] {f}", file=sys.stderr)
    if failures:
        print(f"\ncommand-link check: {len(failures)} dangling reference(s)", file=sys.stderr)
        return 1
    print("command-link check OK (all command→skill cross-references resolve)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
