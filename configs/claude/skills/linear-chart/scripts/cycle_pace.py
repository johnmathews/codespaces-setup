#!/usr/bin/env python3
"""Draw one person's pacing chart for a Linear cycle, as text.

Reads JSON on stdin:

    {
      "team": "HOR",
      "cycle": {"number": 3, "startsAt": "2026-12-09T00:00:00Z", "endsAt": "2026-12-16T00:00:00Z"},
      "issues": [
        {"id": "HOR-147", "statusType": "completed", "completedAt": "2026-12-09T17:30:41Z", "estimate": null},
        ...
      ]
    }

and prints the chart: one row per working day, solid blocks for issues done by
the end of that day, diagonal lines for the gap still left to reach that day's
target, and a done/target column. Only the standard library is used.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

DONE = "█"
SHORT = "╱"
MAX_BAR = 40
OUT_OF_SCOPE = {"canceled", "duplicate"}


@dataclass(frozen=True)
class Issue:
    key: str
    status_type: str
    completed_on: date | None
    weight: float


def parse_time(value: str, tz: ZoneInfo) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(tz)


def load_issues(raw: list[dict[str, Any]], tz: ZoneInfo, points: bool) -> list[Issue]:
    issues: list[Issue] = []
    for item in raw:
        status_type = str(item.get("statusType") or "")
        if status_type in OUT_OF_SCOPE:
            continue
        completed_at = item.get("completedAt")
        completed_on = parse_time(str(completed_at), tz).date() if completed_at else None
        estimate = item.get("estimate")
        weight = float(estimate) if points and isinstance(estimate, int | float) else 1.0
        issues.append(Issue(str(item.get("id")), status_type, completed_on, weight))
    return issues


def working_days(start: date, end_exclusive: date) -> list[date]:
    days: list[date] = []
    day = start
    while day < end_exclusive:
        if day.weekday() < 5:
            days.append(day)
        day += timedelta(days=1)
    return days


def fmt(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else f"{value:.1f}"


def render(payload: dict[str, Any], today: date, tz: ZoneInfo, points: bool) -> str:
    cycle: dict[str, Any] = payload["cycle"]
    start = parse_time(str(cycle["startsAt"]), tz).date()
    end_exclusive = parse_time(str(cycle["endsAt"]), tz).date()
    raw_issues: list[dict[str, Any]] = payload.get("issues") or []
    issues = load_issues(raw_issues, tz, points)

    scope = sum(i.weight for i in issues)
    days = working_days(start, end_exclusive)
    unit = "point" if points else "issue"
    per_block = max(1, math.ceil(scope / MAX_BAR)) if scope else 1

    def blocks(n: float) -> int:
        return round(n / per_block)

    rows: list[tuple[str, str, str, str]] = []
    today_done: float | None = None
    today_target: int | None = None
    for index, day in enumerate(days, start=1):
        target = round(scope * index / len(days)) if days else 0
        label = f"{day:%a} {day.day:>2}"
        if day <= today:
            done = sum(i.weight for i in issues if i.completed_on and i.completed_on <= day)
            bar = DONE * blocks(done) + SHORT * max(0, blocks(target) - blocks(done))
            figure = f"{fmt(done)}/{target}"
            note = "← today, so far" if day == today else ""
            today_done, today_target = done, target  # the last day up to today wins
        else:
            bar = SHORT * blocks(target)
            figure = f"–/{target}"
            note = ""
        rows.append((label, bar, figure, note))

    bar_width = max([blocks(scope)] + [len(r[1]) for r in rows])
    fig_width = max([len("done/target")] + [len(r[2]) for r in rows])
    team = payload.get("team") or ""
    title = f"Your {unit}s, {team} Cycle {cycle.get('number', '')}".replace("  ", " ")
    scale = f"1 block = {per_block} {unit}{'s' if per_block > 1 else ''}"

    lines = [
        f"{title}    {DONE} done   {SHORT} short of target    {scale}, scope {fmt(scope)}",
        "",
        " " * 9 + " " * bar_width + "   " + "done/target".rjust(fig_width),
    ]
    for label, bar, figure, note in rows:
        line = f"{label:<9}{bar:<{bar_width}}   {figure:>{fig_width}}"
        lines.append(f"{line}   {note}".rstrip())

    lines.append("")
    if today < start:
        lines.append(f"The cycle starts {start:%a %-d %b}. Nothing to pace yet.")
    elif today_done is not None and today_target is not None:
        gap = today_done - today_target
        when = "today" if today in days else f"by {max(d for d in days if d <= today):%a}"
        if gap > 0:
            lines.append(f"Ahead of pace: {fmt(today_done)} done against a target of {today_target} {when} (+{fmt(gap)}).")
        elif gap < 0:
            lines.append(f"Behind pace: {fmt(today_done)} done against a target of {today_target} {when} ({fmt(gap)}).")
        else:
            lines.append(f"On pace: {fmt(today_done)} done, target {today_target} {when}.")
    if today >= end_exclusive:
        lines.append("This cycle has ended.")

    open_issues = [i for i in issues if i.completed_on is None]
    if open_issues:
        started = [i.key for i in open_issues if i.status_type == "started"]
        waiting = [i.key for i in open_issues if i.status_type != "started"]
        lines.append(f"Still open ({len(open_issues)}):")
        if started:
            lines.append(f"  In progress: {', '.join(started)}")
        if waiting:
            lines.append(f"  Not started: {', '.join(waiting)}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Draw one person's pacing chart for a Linear cycle, as text.")
    parser.add_argument("--tz", default="Europe/Amsterdam", help="time zone that decides which day an issue closed on")
    parser.add_argument("--today", help="YYYY-MM-DD; defaults to today in --tz (for examples and tests)")
    parser.add_argument("--points", action="store_true", help="weigh issues by estimate (missing = 1) instead of counting them")
    args = parser.parse_args()

    tz = ZoneInfo(args.tz)
    today = date.fromisoformat(args.today) if args.today else datetime.now(tz).date()
    payload = json.load(sys.stdin)
    print(render(payload, today, tz, args.points))
    return 0


if __name__ == "__main__":
    sys.exit(main())
