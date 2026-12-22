#!/usr/bin/env python3
"""How often did a unit pass first time on the model and effort it was given?

`references/team-structure.md` §"Choosing a model" gives each unit of a plan a
model and an effort level from a table, and that table is a judgement. This
script reads the record that tests it. When a unit finishes, Phase 3 writes
three fields into its `run.yaml` entry:

    - { id: W2, status: done, model: sonnet, effort: medium, attempts: 2 }

`model:` and `effort:` are those of the unit's FIRST attempt, and `attempts:`
is the number of attempts it took (a dispatch, or the lead doing the unit
itself). A unit with `attempts: 1` passed its review first time on the planned
settings. One with more was sent back and ran again one step up.

What it prints: one row per model and effort, with the units that first ran
on it, how many passed first time, how many needed another attempt, and how
many were abandoned. The percentage is the first-time share of the units that
were completed, so an abandoned unit does not lower it. Under the table it says
how many runs it read and how many finished units carry no record, so a thin
table is not mistaken for a full one.

What "first time" leaves out: a small miss the lead fixed in place after the
review is not an attempt, so that unit still counts as a first-time pass. And a
unit stopped after two failed reviews appears only once it is done or
abandoned.

Where it reads: every `run.yaml` under a project's `.engineering-team/runs/`.
Give it the main checkout, the `.engineering-team` directory, the `runs`
directory, one run directory or one `run.yaml`. With no argument it uses the
current directory.

`--since YYYY-MM-DD` reads only the runs started on or after that date, taken
from the timestamp in the run's ID (`manual-20261222T090524Z`). `model:` holds
the alias, and an alias moves to each new release, so this is how to count one
release apart from the one before it: give the date the new model arrived. A
run whose ID carries no timestamp is left out, and the coverage line says how
many. Older records say `effort: default`, which the skill has retired: the
level that ran is not known, so those rows stay apart from the named levels.

It is a report, not a gate: it exits 0 whatever the numbers say, and 2 when it
finds no run directory to read. A unit whose `attempts:` is not a whole number
is counted as carrying no record (`check_run.py` E8 is the gate for that).

Stdlib-only, and it reuses `check_run.py`'s parser so the two never disagree
about what a unit line says.

Usage:
    python3 unit_outcomes.py [--since YYYY-MM-DD] [DIR]
    python3 unit_outcomes.py --selftest
"""

from __future__ import annotations

import argparse
import contextlib
import datetime
import io
import pathlib
import re
import sys
import tempfile
from dataclasses import dataclass

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from check_run import RunFile  # the sibling module, found through the line above

FINISHED = ("done", "abandoned")
RUN_DATE_RE = re.compile(r"(\d{8})T\d{6}Z")


def run_date(path: pathlib.Path) -> datetime.date | None:
    """The date in a run's ID, from its directory name: manual-20261222T090524Z."""
    m = RUN_DATE_RE.search(path.parent.name)
    return datetime.datetime.strptime(m.group(1), "%Y%m%d").date() if m else None


def since(run_files: list[pathlib.Path], day: datetime.date) -> tuple[list[pathlib.Path], int]:
    """The runs started on or after `day`, and how many carry no date to judge."""
    kept = [f for f in run_files if (d := run_date(f)) is not None and d >= day]
    undated = sum(run_date(f) is None for f in run_files)
    return kept, undated


@dataclass
class Row:
    """The units that first ran on one model and effort."""

    units: int = 0
    first_time: int = 0
    retried: int = 0
    abandoned: int = 0


@dataclass
class Tally:
    rows: dict[tuple[str, str], Row]
    runs: int
    recorded: int
    unrecorded: int


def find_runs(start: pathlib.Path) -> list[pathlib.Path]:
    """The `run.yaml` files `start` names, wherever in the layout `start` sits.

    `start` is read as exactly one thing, in this order: a `run.yaml`, a run
    directory, a checkout that holds `.engineering-team/runs/`, the
    `.engineering-team` directory, or the `runs` directory. There is no
    fallback from one to the next: a checkout whose `.engineering-team/runs/`
    is empty has no runs, and an unrelated `runs/` beside it is not read.
    """
    if start.is_file():
        return [start] if start.name == "run.yaml" else []
    if (start / "run.yaml").is_file():
        return [start / "run.yaml"]
    if (start / ".engineering-team" / "runs").is_dir():
        base = start / ".engineering-team" / "runs"
    elif start.name == ".engineering-team" and (start / "runs").is_dir():
        base = start / "runs"
    elif start.name == "runs" and start.is_dir():
        base = start
    else:
        return []
    return sorted(base.glob("*/run.yaml"))


def tally(run_files: list[pathlib.Path]) -> Tally:
    rows: dict[tuple[str, str], Row] = {}
    recorded = unrecorded = 0
    for path in run_files:
        for unit in RunFile(path.read_text(encoding="utf-8")).units:
            status = unit.get("status", "")
            if status not in FINISHED:
                continue
            model = unit.get("model", "").lower()
            attempts = unit.get("attempts", "")
            if not model or not (attempts.isdigit() and int(attempts) >= 1):
                unrecorded += 1
                continue
            recorded += 1
            row = rows.setdefault((model, unit.get("effort", "").lower() or "default"), Row())
            row.units += 1
            if status == "abandoned":
                row.abandoned += 1
            elif int(attempts) == 1:
                row.first_time += 1
            else:
                row.retried += 1
    return Tally(rows=rows, runs=len(run_files), recorded=recorded, unrecorded=unrecorded)


def render(t: Tally) -> str:
    lines: list[str] = []
    if t.rows:
        header = ("model", "effort", "units", "first time", "retried", "abandoned")
        body: list[tuple[str, ...]] = []
        for (model, effort), row in sorted(t.rows.items()):
            completed = row.first_time + row.retried
            share = f"{row.first_time} ({round(100 * row.first_time / completed)}%)" if completed else "0"
            body.append((model, effort, str(row.units), share, str(row.retried), str(row.abandoned)))
        widths = [max(len(r[i]) for r in [header, *body]) for i in range(len(header))]
        for r in [header, *body]:
            lines.append("  ".join(cell.ljust(widths[i]) for i, cell in enumerate(r)).rstrip())
        lines.append("")
    else:
        lines.append("No finished unit carries a record yet (model:, effort:, attempts: in run.yaml).")
    lines.append(f"{t.runs} run(s) read; {t.recorded} finished unit(s) with a record, {t.unrecorded} without.")
    return "\n".join(lines)


def selftest() -> int:
    """Two runs built on disk: every bucket filled once, plus the units the
    tally must leave out (unfinished, no record, unreadable attempts)."""
    failed: list[str] = []

    def expect(ok: bool, what: str) -> None:
        if not ok:
            failed.append(what)

    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        runs = root / ".engineering-team" / "runs"
        (runs / "a").mkdir(parents=True)
        (runs / "b").mkdir()
        (runs / "a" / "run.yaml").write_text(
            "run: a\nphase: complete\nscope: full\nunits:\n"
            "  - { id: W1, status: done, model: Sonnet, effort: Default, attempts: 1 }\n"
            "  - { id: W2, status: done, model: sonnet, effort: default, attempts: 2 }\n"
            "  - { id: W3, status: done }\n"
            "  - { id: W4, status: in-progress, model: sonnet, effort: default, attempts: 1 }\n",
            encoding="utf-8")
        (runs / "b" / "run.yaml").write_text(
            "run: b\nphase: 3\nscope: full\nunits:   # a commented header\n"
            "  - { id: W1, status: done, model: opus, effort: xhigh, attempts: 1 }\n"
            "  - { id: W2, status: abandoned, why: blocked, model: sonnet, effort: default, attempts: 2 }\n"
            "  - { id: W3, status: done, model: opus, attempts: 1 }\n"
            "  - { id: W4, status: done, model: opus, effort: default, attempts: twice }\n",
            encoding="utf-8")

        for start in (root, root / ".engineering-team", runs):
            expect(len(find_runs(start)) == 2, f"find_runs from {start.name or 'root'}: both runs found")
        expect(find_runs(root / "nowhere") == [], "find_runs: a missing directory finds nothing")
        for start in (runs / "a", runs / "a" / "run.yaml"):
            expect(find_runs(start) == [runs / "a" / "run.yaml"], f"find_runs: one run from {start.name}")
        other = root / "other"
        (other / ".engineering-team" / "runs").mkdir(parents=True)
        (other / "runs" / "exp1").mkdir(parents=True)
        (other / "runs" / "exp1" / "run.yaml").write_text("run: not-ours\n", encoding="utf-8")
        expect(find_runs(other) == [], "find_runs: an empty .engineering-team/runs does not fall back to an unrelated runs/")

        t = tally(find_runs(root))
        expect((t.runs, t.recorded, t.unrecorded) == (2, 5, 2),
               f"counts: 2 runs, 5 recorded, 2 without (no record; unreadable attempts): {(t.runs, t.recorded, t.unrecorded)}")
        sonnet = t.rows.get(("sonnet", "default"), Row())
        expect((sonnet.units, sonnet.first_time, sonnet.retried, sonnet.abandoned) == (3, 1, 1, 1),
               f"sonnet/default: 3 units, 1 first time, 1 retried, 1 abandoned; the in-progress unit is left out: {sonnet}")
        expect(t.rows.get(("opus", "xhigh"), Row()).first_time == 1, "opus/xhigh: one unit, first time")
        expect(t.rows.get(("opus", "default"), Row()).units == 1, "a unit with no effort: counted under default")

        text = render(t)
        expect("sonnet  default  3      1 (50%)" in text,
               f"render: the sonnet row, aligned, upper case folded, share of the two completed units:\n{text}")
        only_abandoned = Tally(rows={("opus", "default"): Row(units=1, abandoned=1)}, runs=1, recorded=1, unrecorded=0)
        expect("opus   default  1      0 " in render(only_abandoned), "render: a row with nothing completed shows 0, no division")
        expect(text.endswith("2 run(s) read; 5 finished unit(s) with a record, 2 without."), "render: the coverage line is last")
        expect("No finished unit carries a record yet" in render(tally([])), "render: an empty tally says so")
        with contextlib.redirect_stdout(io.StringIO()):
            codes = (main([str(root)]), main([str(root / "nowhere")]))
        expect(codes == (0, 2), f"exit 0 with runs, 2 with none: {codes}")

        dated = root / "dated" / ".engineering-team" / "runs"
        for name in ("manual-20261210T080000Z", "manual-20261222T090524Z", "handwritten"):
            (dated / name).mkdir(parents=True)
            (dated / name / "run.yaml").write_text(
                f"run: {name}\nphase: complete\nscope: full\nunits:\n"
                "  - { id: W1, status: done, model: sonnet, effort: medium, attempts: 1 }\n", encoding="utf-8")
        files = find_runs(dated.parent.parent)
        expect(run_date(files[0]) is None and run_date(files[2]) == datetime.date(2026, 12, 22),
               f"run_date: none for an undated ID, the date for a timestamped one: {[run_date(f) for f in files]}")
        kept, undated = since(files, datetime.date(2026, 12, 22))
        expect([f.parent.name for f in kept] == ["manual-20261222T090524Z"] and undated == 1,
               f"since: an earlier run and an undated one are left out: {[f.parent.name for f in kept]}, {undated}")
        kept, _ = since(files, datetime.date(2026, 12, 10))
        expect(len(kept) == 2, "since: the boundary day is included")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["--since", "2026-12-22", str(dated.parent.parent)])
        expect(code == 0 and "1 run(s) read" in out.getvalue() and "1 with no date" in out.getvalue(),
               f"main --since: one run read, the undated one reported:\n{out.getvalue()}")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            expect(main(["--since", "22-12-2026", str(root)]) == 2, "main: a malformed date exits 2")

    for what in failed:
        print(f"FAIL {what}")
    if failed:
        print(f"\nFAIL: {len(failed)} check(s) did not hold")
        return 1
    print("unit-outcomes selftest OK")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir", nargs="?", default=None)
    ap.add_argument("--since", metavar="YYYY-MM-DD", type=datetime.date.fromisoformat,
                    help="only runs whose ID timestamp is on or after this date")
    ap.add_argument("--selftest", action="store_true")
    try:
        args = ap.parse_args(argv)
    except SystemExit:
        return 2
    if args.selftest:
        return selftest()
    start = pathlib.Path(args.dir) if args.dir else pathlib.Path.cwd()
    run_files = find_runs(start)
    if not run_files:
        print(f"No run.yaml found under {start} (looked in .engineering-team/runs/, runs/ and the directory itself).")
        return 2
    undated = 0
    if args.since:
        run_files, undated = since(run_files, args.since)
    print(render(tally(run_files)))
    if args.since:
        print(f"Since {args.since}: runs started earlier left out" + (f", and {undated} with no date in the ID." if undated else "."))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
