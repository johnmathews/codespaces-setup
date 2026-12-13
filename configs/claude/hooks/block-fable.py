#!/usr/bin/env python3
"""PreToolUse hook: refuse any tool call that would run a Fable model.

The user's rule is that Claude Code never runs on Fable: it is never worth its
cost. Only `opus` and `sonnet` are used. The engineering-team skill states the
rule (`references/team-structure.md` §"Choosing a model"); this hook is the
backstop for a session that misses it, inside the skill or outside it.

It refuses, with exit code 2 and the reason on stderr:

- an Agent (or older Task) dispatch whose `model` names fable;
- a Workflow script, inline or by `scriptPath`, that passes `model: 'fable'`
  to an agent;
- a Bash command that starts `claude` with `--model fable` (or
  `--fallback-model`), or sets an `ANTHROPIC_*MODEL` variable to fable. That
  covers the hand-over's start command (`/prompt` Step 4c).

What it cannot see: an agent that names no model inherits the lead's, so under
a lead on Fable it runs on Fable without any tool call saying so. The skill
closes that by naming the model on every dispatch, and
`scripts/model_usage.py` reports it after the fact.

It fails open: input it cannot parse is allowed, because a broken hook that
blocks every tool call is worse than the rare call it would have caught.

Usage:
    block-fable.py                       # as a hook: tool call JSON on stdin
    block-fable.py --install [SETTINGS]  # register it in settings.json (idempotent)
    block-fable.py --selftest

`--install` adds one PreToolUse entry to SETTINGS (default
`~/.claude/settings.json`) and leaves every other setting as it was. Run again,
it changes nothing. `scripts/17-claude-skills.sh` runs it on every setup, and
`/sync-claude` (`scripts/sync-claude.sh`) after every sync, so a machine that
pulls this file gets it registered with no further step.
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

FABLE_RE = re.compile(r"fable", re.IGNORECASE)
# `model: 'fable'`, `model: "claude-fable-5-2"`, `"model": "fable"` in a script.
WORKFLOW_MODEL_RE = re.compile(r"""\bmodel["']?\s*:\s*["'`][^"'`\n]*fable""", re.IGNORECASE)
# `claude ... --model fable`, `--model=claude-fable-5-2`, `--fallback-model fable`.
CLI_MODEL_RE = re.compile(
    r"""\bclaude\b[^|;&\n]*--(?:fallback-)?model(?:\s+|=)["']?[\w.\[\]-]*fable""", re.IGNORECASE)
# `ANTHROPIC_MODEL=fable`, `ANTHROPIC_DEFAULT_OPUS_MODEL=claude-fable-5-2`.
ENV_MODEL_RE = re.compile(r"""\bANTHROPIC_\w*MODEL=["']?[\w.\[\]-]*fable""", re.IGNORECASE)

MATCHER = "Agent|Task|Workflow|Bash"
COMMAND = 'python3 "$HOME/.claude/hooks/block-fable.py"'
REASON = ("Blocked by ~/.claude/hooks/block-fable.py: Fable is never used, because it is never worth "
          "its cost. Use opus, or sonnet where the engineering-team skill gives it "
          "(references/team-structure.md, \"Choosing a model\").")


def verdict(event: dict[str, Any]) -> str | None:
    """The reason to refuse this tool call, or None to allow it."""
    tool = event.get("tool_name")
    raw = event.get("tool_input")
    params: dict[str, Any] = raw if isinstance(raw, dict) else {}
    if tool in ("Agent", "Task"):
        model = params.get("model")
        if isinstance(model, str) and FABLE_RE.search(model):
            return f"{REASON} The dispatch asked for model {model!r}."
    elif tool == "Workflow":
        script = params.get("script")
        texts = [script] if isinstance(script, str) else []
        path = params.get("scriptPath")
        if isinstance(path, str):
            try:
                texts.append(Path(path).expanduser().read_text(encoding="utf-8", errors="replace"))
            except OSError:
                pass
        if any(WORKFLOW_MODEL_RE.search(t) for t in texts):
            return f"{REASON} The workflow script passes a fable model to an agent."
    elif tool == "Bash":
        command = params.get("command")
        if isinstance(command, str) and (CLI_MODEL_RE.search(command) or ENV_MODEL_RE.search(command)):
            return f"{REASON} The command starts Claude Code on a fable model."
    return None


def run_hook(stdin_text: str) -> tuple[int, str]:
    """Exit code and stderr text for one hook call. Fails open on bad input."""
    try:
        event = json.loads(stdin_text)
    except ValueError:
        return 0, ""
    if not isinstance(event, dict):
        return 0, ""
    reason = verdict(event)
    return (2, reason) if reason else (0, "")


def install(settings_path: Path) -> bool:
    """Register the hook in settings.json. True when the file changed."""
    settings: dict[str, Any] = {}
    if settings_path.exists():
        text = settings_path.read_text(encoding="utf-8")
        if text.strip():
            loaded = json.loads(text)  # a broken settings file is the user's to fix: fail loudly
            if not isinstance(loaded, dict):
                raise ValueError(f"{settings_path} does not hold a JSON object")
            settings = loaded
    hooks = settings.setdefault("hooks", {})
    entries = hooks.setdefault("PreToolUse", [])
    for entry in entries:
        for hook in entry.get("hooks", []) if isinstance(entry, dict) else []:
            if isinstance(hook, dict) and "block-fable.py" in str(hook.get("command", "")):
                return False
    entries.append({"matcher": MATCHER, "hooks": [{"type": "command", "command": COMMAND, "timeout": 10}]})
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    # Write beside the target and rename, so a crash never leaves half a file.
    # Resolve first: ~/.claude may be a symlink (19-claude-config-dir.sh).
    target = settings_path.resolve()
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=".settings-", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)
        f.write("\n")
    if target.exists():
        os.chmod(tmp, target.stat().st_mode & 0o777)
    os.replace(tmp, target)
    return True


def selftest() -> int:
    failed = 0

    def expect(cond: bool, msg: str) -> None:
        nonlocal failed
        print(("ok   " if cond else "FAIL ") + msg)
        failed += not cond

    def call(tool: str, **params: Any) -> int:
        return run_hook(json.dumps({"tool_name": tool, "tool_input": params}))[0]

    expect(call("Agent", model="fable", prompt="x") == 2, "Agent with model fable: refused")
    expect(call("Agent", model="claude-fable-5-2") == 2, "Agent with a full fable model ID: refused")
    expect(call("Task", model="Fable") == 2, "the older Task tool name, any case: refused")
    expect(call("Agent", model="opus") == 0 and call("Agent", model="sonnet") == 0, "opus and sonnet: allowed")
    expect(call("Agent", prompt="write a fable about a fox") == 0, "no model, fable in the prompt: allowed")
    expect(call("Workflow", script="agent(p, { label: 'x', model: 'fable' })") == 2, "Workflow script with model fable: refused")
    expect(call("Workflow", script='agent(p, {"model": "claude-fable-5-2"})') == 2, "Workflow script, JSON-style key: refused")
    expect(call("Workflow", script="agent(p, { model: 'sonnet' }) // never fable") == 0, "Workflow on sonnet with a comment: allowed")
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "wf.js"
        script.write_text("agent(p, { model: 'fable' })", encoding="utf-8")
        expect(call("Workflow", scriptPath=str(script)) == 2, "Workflow by scriptPath with model fable: refused")
        expect(call("Workflow", scriptPath=str(Path(tmp) / "missing.js")) == 0, "Workflow with an unreadable scriptPath: allowed")
    expect(call("Bash", command="cd /w && claude --dangerously-skip-permissions --model fable --bg 'x'") == 2,
           "claude --model fable: refused")
    expect(call("Bash", command="claude --model=claude-fable-5-2 -p hi") == 2, "claude --model=<fable id>: refused")
    expect(call("Bash", command="claude --fallback-model fable -p hi") == 2, "claude --fallback-model fable: refused")
    expect(call("Bash", command="ANTHROPIC_MODEL=fable claude -p hi") == 2, "ANTHROPIC_MODEL=fable: refused")
    expect(call("Bash", command="claude --model opus --effort xhigh --bg 'x'") == 0, "claude --model opus: allowed")
    expect(call("Bash", command="grep -rn fable docs/") == 0, "a command that only mentions fable: allowed")
    expect(call("Bash", command="echo '--model fable'") == 0, "--model fable without claude: allowed")
    expect(run_hook("not json") == (0, "") and run_hook("[]") == (0, ""), "unparseable input fails open")
    code, err = run_hook(json.dumps({"tool_name": "Agent", "tool_input": {"model": "fable"}}))
    expect(code == 2 and "opus" in err and "block-fable.py" in err, "the refusal names the hook and says to use opus")

    with tempfile.TemporaryDirectory() as tmp:
        settings = Path(tmp) / "settings.json"
        settings.write_text(json.dumps({"model": "opus", "hooks": {"PreToolUse": [
            {"matcher": "Bash", "hooks": [{"type": "command", "command": "other.sh"}]}]}}), encoding="utf-8")
        expect(install(settings) is True, "install: adds the entry")
        data = json.loads(settings.read_text(encoding="utf-8"))
        pre = data["hooks"]["PreToolUse"]
        expect(data["model"] == "opus" and pre[0]["hooks"][0]["command"] == "other.sh" and len(pre) == 2,
               "install: keeps every other setting and hook")
        expect(pre[1]["matcher"] == MATCHER and pre[1]["hooks"][0]["command"] == COMMAND,
               "install: the entry matches Agent, Task, Workflow and Bash")
        before = settings.read_text(encoding="utf-8")
        expect(install(settings) is False and settings.read_text(encoding="utf-8") == before,
               "install: a second run changes nothing")
        fresh = Path(tmp) / "new" / "settings.json"
        expect(install(fresh) is True and json.loads(fresh.read_text(encoding="utf-8"))["hooks"]["PreToolUse"][0]["matcher"] == MATCHER,
               "install: creates a missing settings file")
        real = Path(tmp) / "real"
        real.mkdir()
        (real / "settings.json").write_text("{}", encoding="utf-8")
        link = Path(tmp) / "link"
        link.symlink_to(real)
        install(link / "settings.json")
        expect(link.is_symlink() and "block-fable" in (real / "settings.json").read_text(encoding="utf-8"),
               "install: writes through a symlinked config dir, leaving the link")

    print()
    if failed:
        print(f"FAIL: {failed} selftest case(s) did not behave as specified")
        return 1
    print("OK: every selftest case behaves as specified")
    return 0


def main(argv: list[str]) -> int:
    if argv[1:2] == ["--selftest"]:
        return selftest()
    if argv[1:2] == ["--install"]:
        target = Path(argv[2]) if len(argv) > 2 else Path.home() / ".claude" / "settings.json"
        changed = install(target)
        print(f"[block-fable] {target}: {'hook registered' if changed else 'hook already registered'}")
        return 0
    if len(argv) > 1:
        print("usage: block-fable.py [--install [SETTINGS] | --selftest]", file=sys.stderr)
        return 2
    code, err = run_hook(sys.stdin.read())
    if err:
        print(err, file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
