#!/usr/bin/env python3
"""End-to-end tests for bin/pim (and bin/pup, the same file).

Each test runs the real script against a fake `az` (fake_az.py, put first on
PATH) whose Azure state lives in a temporary JSON file, then asserts on the exit
code, the output and the calls the fake logged. No network, no Azure login,
stdlib only, so it runs in CI.

    python3 tests/pim/run.py
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PIM = REPO / "bin/pim"
PUP = REPO / "bin/pup"
ARM = "https://management.azure.com"

SUB1 = "11111111-aaaa-4aaa-8aaa-111111111111"
SUB2 = "22222222-bbbb-4bbb-8bbb-222222222222"
PRINCIPAL = "99999999-9999-4999-8999-999999999999"
ROLES = {
    "Contributor": "b24988ac-6180-42a0-ab88-20f7382dd24c",
    "Owner": "8e3af657-a8ff-443c-a75c-2fe8c4bcb635",
    "User Access Administrator": "18d7d88d-d35e-4fb5-a5c3-7773c20a72d9",
    "Role Based Access Control Administrator": "f58310d9-a9f6-439a-9e8d-f62e7b41a168",
    "Reader": "acdd72a7-3385-48ef-bd42-f606fba81ae7",
}
SUBSCRIPTIONS = [
    {"id": SUB1, "name": "Dev Sub", "state": "Enabled", "tenantId": "t", "isDefault": True},
    {"id": SUB2, "name": "Data Sub", "state": "Enabled", "tenantId": "t", "isDefault": False},
    {"id": "33333333-cccc-4ccc-8ccc-333333333333", "name": "Old Sub", "state": "Disabled",
     "tenantId": "t", "isDefault": False},
]
# Every subcommand and flag the plan (§1.1) names; the help must show them all.
SUBCOMMANDS = ["list", "status", "up", "down"]
UP_FLAGS = ["--dry-run", "-j", "--justification", "--duration", "--role", "--subscription", "--rg"]
DOWN_FLAGS = ["--dry-run", "--role", "--subscription", "--rg"]


def rg(sub: str, name: str) -> str:
    return f"/subscriptions/{sub}/resourceGroups/{name}"


def sub_scope(sub: str) -> str:
    return f"/subscriptions/{sub}"


def role_id(sub: str, role: str) -> str:
    return f"/subscriptions/{sub}/providers/Microsoft.Authorization/roleDefinitions/{ROLES[role]}"


def scope_info(scope: str) -> dict[str, str]:
    if "/resourceGroups/" in scope:
        return {"id": scope, "displayName": scope.rsplit("/", 1)[1], "type": "resourcegroup"}
    sub = scope.rsplit("/", 1)[1]
    name = next(s["name"] for s in SUBSCRIPTIONS if s["id"] == sub)
    return {"id": scope, "displayName": name, "type": "subscription"}


def sub_of(scope: str) -> str:
    return scope.split("/")[2]


def schedule_guid(n: int) -> str:
    """The roleEligibilitySchedule GUID of eligibility n: what an activation links."""
    return f"5{n:07d}-0000-4000-8000-000000000000"


def eligibility(role: str, scope: str, n: int, member_type: str = "Direct",
                principal: str = PRINCIPAL) -> dict:
    guid = f"e{n:07d}-0000-4000-8000-000000000000"
    return {
        "id": f"{scope}/providers/Microsoft.Authorization/roleEligibilityScheduleInstances/{guid}",
        "name": guid,
        "type": "Microsoft.Authorization/roleEligibilityScheduleInstances",
        "properties": {
            "scope": scope,
            "roleDefinitionId": role_id(sub_of(scope), role),
            "principalId": principal,
            "principalType": "User" if member_type == "Direct" else "Group",
            "roleEligibilityScheduleId": f"{scope}/providers/Microsoft.Authorization/roleEligibilitySchedules/{schedule_guid(n)}",
            "status": "Provisioned",
            "memberType": member_type,
            "startDateTime": "2026-01-01T00:00:00Z",
            "endDateTime": None,
            "expandedProperties": {
                "principal": {"id": PRINCIPAL, "displayName": "John", "type": "User"},
                "roleDefinition": {"id": role_id(sub_of(scope), role), "displayName": role, "type": "BuiltInRole"},
                "scope": scope_info(scope),
            },
        },
    }


def assignment(role: str, scope: str, n: int, end: str | None, linked: bool,
               assignment_type: str = "Assigned") -> dict:
    guid = f"a{n:07d}-0000-4000-8000-000000000000"
    return {
        "id": f"{scope}/providers/Microsoft.Authorization/roleAssignmentScheduleInstances/{guid}",
        "name": guid,
        "properties": {
            "scope": scope,
            "roleDefinitionId": role_id(sub_of(scope), role),
            "principalId": PRINCIPAL,
            "principalType": "User",
            "linkedRoleEligibilityScheduleId": (
                f"{scope}/providers/Microsoft.Authorization/roleEligibilitySchedules/{schedule_guid(n)}"
                if linked else None),
            "assignmentType": assignment_type,
            "memberType": "Direct",
            "status": "Provisioned",
            "startDateTime": "2026-12-21T08:00:00Z",
            "endDateTime": end,
            "expandedProperties": {
                "roleDefinition": {"id": role_id(sub_of(scope), role), "displayName": role, "type": "BuiltInRole"},
                "scope": scope_info(scope),
            },
        },
    }


def policy(role: str, scope: str, max_duration: str, enabled: tuple[str, ...] = ("Justification",),
           approval: bool = False) -> dict:
    return {
        "id": f"{scope}/providers/Microsoft.Authorization/roleManagementPolicyAssignments/p_{ROLES[role]}",
        "properties": {
            "scope": scope,
            "roleDefinitionId": role_id(sub_of(scope), role),
            "policyId": f"{scope}/providers/Microsoft.Authorization/roleManagementPolicies/p",
            "effectiveRules": [
                # A distractor: the eligibility expiry, not the activation maximum.
                {"id": "Expiration_Admin_Eligibility", "ruleType": "RoleManagementPolicyExpirationRule",
                 "isExpirationRequired": False, "maximumDuration": "P365D"},
                {"id": "Expiration_EndUser_Assignment", "ruleType": "RoleManagementPolicyExpirationRule",
                 "isExpirationRequired": True, "maximumDuration": max_duration},
                {"id": "Enablement_EndUser_Assignment", "ruleType": "RoleManagementPolicyEnablementRule",
                 "enabledRules": list(enabled)},
                {"id": "Approval_EndUser_Assignment", "ruleType": "RoleManagementPolicyApprovalRule",
                 "setting": {"isApprovalRequired": approval}},
            ],
        },
    }


def eligibilities() -> dict[str, list[dict]]:
    app, data, other = rg(SUB1, "rg-app-dev"), rg(SUB1, "rg-data-dev"), rg(SUB1, "rg-other")
    return {
        sub_scope(SUB1): [
            eligibility("Contributor", app, 1),
            eligibility("Contributor", app, 1),  # the same instance twice: shown once
            eligibility("Contributor", data, 2),
            eligibility("Owner", sub_scope(SUB1), 3),
            eligibility("User Access Administrator", app, 4),
            eligibility("Role Based Access Control Administrator", app, 5),
            eligibility("Reader", other, 6),
        ],
        sub_scope(SUB2): [eligibility("Contributor", rg(SUB2, "rg-x"), 7)],
    }


def policies() -> dict[str, list[dict]]:
    app = rg(SUB1, "rg-app-dev")
    return {
        app: [policy("Reader", app, "PT12H"),  # another role at the same scope: must not be read
              policy("Contributor", app, "PT8H"),
              policy("User Access Administrator", app, "PT1H"),
              policy("Role Based Access Control Administrator", app, "PT2H30M")],
        rg(SUB1, "rg-data-dev"): [policy("Contributor", rg(SUB1, "rg-data-dev"), "PT4H")],
        sub_scope(SUB1): [policy("Owner", sub_scope(SUB1), "P1D")],
        rg(SUB1, "rg-other"): [policy("Reader", rg(SUB1, "rg-other"), "PT8H")],
        rg(SUB2, "rg-x"): [policy("Contributor", rg(SUB2, "rg-x"), "PT8H")],
    }


def iso_z(when: datetime, digits: int = 7) -> str:
    """ARM's own shape: seven fractional digits and a Z."""
    return when.strftime("%Y-%m-%dT%H:%M:%S.") + f"{when.microsecond:06d}0"[:digits] + "Z"


class Env:
    """A temporary Azure state plus a PATH that resolves `az` to the fake."""

    def __init__(self, tmp: Path, **state: object) -> None:
        self.tmp = tmp
        self.state = tmp / "state.json"
        self.log = tmp / "calls.log"
        self.log.write_text("")
        full = {"subscriptions": SUBSCRIPTIONS, "eligibilities": eligibilities(), "active": {},
                "policies": policies()}
        full.update(state)
        self.state.write_text(json.dumps(full))
        self.bindir = tmp / "fakebin"
        self.bindir.mkdir()
        az = self.bindir / "az"
        az.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{HERE / "fake_az.py"}" "$@"\n')
        az.chmod(0o755)
        self.env = {**os.environ, "PATH": f"{self.bindir}{os.pathsep}{os.environ['PATH']}",
                    "FAKE_AZ_STATE": str(self.state), "FAKE_AZ_LOG": str(self.log), "TZ": "UTC"}
        self.outside = tmp / "outside"  # not a git repo
        self.outside.mkdir()

    def run(self, *args: str, cwd: Path | None = None, script: Path = PIM,
            env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run([sys.executable, str(script), *args], env={**self.env, **(env or {})},
                              cwd=cwd or self.outside, capture_output=True, text=True)

    def git_repo(self, config: str | None) -> Path:
        repo = self.tmp / "work"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        if config is not None:
            (repo / ".azure-pim.toml").write_text(config)
        deep = repo / "src" / "deep"
        deep.mkdir(parents=True)
        return deep

    def calls(self) -> list[dict]:
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def urls(self) -> list[str]:
        return [c["url"] for c in self.calls() if "url" in c]

    def expect_read_only(self) -> None:
        writes = [c for c in self.calls() if c.get("method", "GET") != "GET"]
        expect(writes == [], f"a read-only path made a write: {writes}")
        expect(all(c["argv"][:1] in (["rest"], ["account"]) or c["argv"][:3] == ["ad", "signed-in-user", "show"]
                   for c in self.calls()),
               f"an unexpected az call: {self.calls()}")


CONFIG = f"""role = "Contributor"
justification = "dev"

[[scope]]
subscription = "{SUB1}"
resource_groups = ["rg-app-dev", "rg-data-dev"]
"""


def expect(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)


def ok(out: subprocess.CompletedProcess[str], code: int = 0) -> None:
    expect(out.returncode == code,
           f"expected exit {code}, got {out.returncode}\nstdout:\n{out.stdout}\nstderr:\n{out.stderr}")
    expect("Traceback" not in out.stderr, f"a traceback leaked:\n{out.stderr}")


def rows(stdout: str, header_first: str) -> tuple[str, list[str]]:
    lines = [line for line in stdout.splitlines()]
    start = next(i for i, line in enumerate(lines) if line.startswith(header_first))
    body = []
    for line in lines[start + 1:]:
        if not line.strip():
            break
        body.append(line)
    return lines[start], body


def expect_aligned(header: str, body: list[str]) -> None:
    for col in re.finditer(r"(?<=  )\S", header):
        i = col.start()
        for line in body:
            if len(line) > i:
                expect(line[i - 2:i] == "  " or line[i - 1] == " ",
                       f"column at {i} not aligned:\n{header}\n{line}")


# ---- help and dispatch -----------------------------------------------------

def test_no_args_prints_the_same_help_as_help_flag(tmp: Path) -> None:
    env = Env(tmp)
    bare, flag, short = env.run(), env.run("--help"), env.run("-h")
    for out in (bare, flag, short):
        ok(out)
    expect(bare.stdout == flag.stdout == short.stdout, "pim, pim --help and pim -h differ")
    for word in SUBCOMMANDS + UP_FLAGS + DOWN_FLAGS + ["pup", ".azure-pim.toml", "Examples"]:
        expect(word in flag.stdout, f"help does not name {word!r}:\n{flag.stdout}")
    expect(env.calls() == [], f"help called az: {env.calls()}")


def test_subcommand_help_names_its_flags(tmp: Path) -> None:
    env = Env(tmp)
    for sub, flags in (("up", UP_FLAGS), ("down", DOWN_FLAGS), ("status", ["--subscription"]),
                       ("list", ["--subscription"])):
        out = env.run(sub, "--help")
        ok(out)
        for flag in flags:
            expect(flag in out.stdout, f"pim {sub} --help lacks {flag}:\n{out.stdout}")


def test_pup_help_shows_up_flags(tmp: Path) -> None:
    env = Env(tmp)
    renamed = tmp / "pup"
    shutil.copy(PIM, renamed)
    for script in (PUP, renamed):
        out = env.run("--help", script=script)
        ok(out)
        expect(out.stdout.startswith("usage: pup"), f"{script}: usage is not pup's:\n{out.stdout}")
        for flag in UP_FLAGS:
            expect(flag in out.stdout, f"{script}: pup --help lacks {flag}:\n{out.stdout}")
    expect(env.run("--help").stdout != env.run("--help", script=renamed).stdout,
           "pup --help printed pim's help")


def test_bin_files_are_installed_shape(tmp: Path) -> None:
    expect(PUP.is_symlink() and os.readlink(PUP) == "pim", "bin/pup is not a relative symlink to pim")
    expect(PIM.stat().st_mode & 0o777 == 0o755, f"bin/pim mode is {oct(PIM.stat().st_mode & 0o777)}")
    head = PIM.read_text().splitlines()
    # pim runs inside other people's repos: --no-config stops uv reading their uv.toml or
    # [tool.uv] (an index or Python download mirror), and --python overrides a .python-version.
    expect(head[0] == "#!/usr/bin/env -S uv run --quiet --no-config --python >=3.11 --script",
           f"shebang: {head[0]}")
    text = "\n".join(head[:12])
    expect('requires-python = ">=3.11"' in text and "dependencies = []" in text, "PEP 723 block missing")


def test_bad_flags_are_usage_errors(tmp: Path) -> None:
    env = Env(tmp)
    out = env.run("up", "--duration", "soon")
    ok(out, 2)
    expect("--duration" in out.stderr and "4h" in out.stderr, f"bad duration message: {out.stderr}")
    out = env.run("status", "--subscription", "not-a-guid")
    ok(out, 2)
    expect("subscription ID" in out.stderr, f"bad subscription message: {out.stderr}")
    out = env.run("frobnicate")
    ok(out, 2)
    expect(env.calls() == [], f"a usage error called az: {env.calls()}")


# ---- config ----------------------------------------------------------------

def test_config_found_from_subdirectory_and_flag_overrides_it(tmp: Path) -> None:
    env = Env(tmp, active={sub_scope(SUB1): [], sub_scope(SUB2): []})
    deep = env.git_repo(CONFIG)
    out = env.run("status", cwd=deep)
    ok(out)
    urls = env.urls()
    expect(any(SUB1 in u for u in urls), f"config subscription not queried: {urls}")
    expect(not any(SUB2 in u for u in urls), f"a subscription outside the config was queried: {urls}")

    env.log.write_text("")
    out = env.run("status", "--subscription", SUB2, cwd=deep)
    ok(out)
    urls = env.urls()
    expect(any(SUB2 in u for u in urls) and not any(SUB1 in u for u in urls),
           f"--subscription did not override the config: {urls}")
    env.expect_read_only()


def test_list_marks_config_scopes_from_a_subdirectory(tmp: Path) -> None:
    env = Env(tmp)
    deep = env.git_repo(CONFIG)
    out = env.run("list", cwd=deep)
    ok(out)
    _, body = rows(out.stdout, "ROLE")
    expect(any("rg-app-dev" in line and line.startswith("Contributor") and " yes" in line for line in body),
           f"rg-app-dev not marked as in the config:\n{out.stdout}")
    expect(any("rg-data-dev" in line and " yes" in line for line in body), f"rg-data-dev not marked:\n{out.stdout}")
    expect(not any("rg-other" in line and " yes" in line for line in body), f"rg-other marked:\n{out.stdout}")
    expect(not any("rg-x" in line and " yes" in line for line in body), f"rg-x marked:\n{out.stdout}")


def test_outside_a_git_repo_there_is_no_config(tmp: Path) -> None:
    env = Env(tmp, active={})
    (env.outside / ".azure-pim.toml").write_text("not = valid = toml")  # ignored: not a git root
    out = env.run("list")
    ok(out)
    _, body = rows(out.stdout, "ROLE")
    expect(body and not any(" yes" in line for line in body), f"a scope was marked without a config:\n{out.stdout}")
    env.log.write_text("")
    ok(env.run("status"))
    urls = env.urls()
    expect(any(SUB1 in u for u in urls) and any(SUB2 in u for u in urls),
           f"status without config should read every enabled subscription: {urls}")
    expect(not any("33333333" in u for u in urls), f"a disabled subscription was queried: {urls}")


def bad_config(tmp: Path, text: str, *needles: str) -> None:
    env = Env(tmp)
    deep = env.git_repo(text)
    out = env.run("status", cwd=deep)
    ok(out, 2)
    for needle in (".azure-pim.toml", *needles):
        expect(needle in out.stderr, f"config error lacks {needle!r}:\n{out.stderr}")
    expect(env.calls() == [], f"a bad config still called az: {env.calls()}")


def test_config_resource_groups_must_be_a_list(tmp: Path) -> None:
    bad_config(tmp, f'[[scope]]\nsubscription = "{SUB1}"\nresource_groups = "rg-app-dev"\n',
               "resource_groups", "list")


def test_config_unknown_key_is_named(tmp: Path) -> None:
    bad_config(tmp, f'rgs = ["a"]\n[[scope]]\nsubscription = "{SUB1}"\nresource_groups = ["a"]\n',
               "rgs", "role", "justification", "scope")


def test_config_subscription_must_be_an_id(tmp: Path) -> None:
    bad_config(tmp, '[[scope]]\nsubscription = "Dev Sub"\nresource_groups = ["a"]\n',
               "subscription", "Dev Sub", "subscription ID")


def test_config_toml_syntax_error_names_the_line(tmp: Path) -> None:
    bad_config(tmp, 'role = "Contributor"\n[[scope]\n', "line 2")


# ---- list ------------------------------------------------------------------

def test_list_prints_role_scope_policy_max_and_flags_higher_roles(tmp: Path) -> None:
    env = Env(tmp)
    out = env.run("list")
    ok(out)
    header, body = rows(out.stdout, "ROLE")
    for col in ("ROLE", "SCOPE", "MAX", "CONFIG", "NOTE"):
        expect(col in header, f"header lacks {col}: {header}")
    expect_aligned(header, body)

    def row(role: str, scope: str) -> str:
        found = [line for line in body if line.startswith(role + "  ") and scope in line]
        expect(len(found) == 1, f"expected one {role} row on {scope}, got {found}:\n{out.stdout}")
        return found[0]

    expect(re.search(r"\b8h\b", row("Contributor", "Dev Sub / rg-app-dev")) is not None, "Contributor max not 8h")
    expect(re.search(r"\b4h\b", row("Contributor", "Dev Sub / rg-data-dev")) is not None, "rg-data-dev max not 4h")
    expect(re.search(r"\b8h\b", row("Contributor", "Data Sub / rg-x")) is not None, "rg-x max not 8h")
    owner = row("Owner", "Dev Sub")
    expect("24h" in owner and "higher than Contributor" in owner, f"Owner row: {owner}")
    uaa = row("User Access Administrator", "rg-app-dev")
    expect("1h" in uaa and "higher than Contributor" in uaa, f"UAA row: {uaa}")
    rbac = row("Role Based Access Control Administrator", "rg-app-dev")
    expect("2h 30m" in rbac and "higher than Contributor" in rbac, f"RBAC Admin row: {rbac}")
    reader = row("Reader", "rg-other")
    expect("higher" not in reader and "12h" not in reader, f"Reader row: {reader}")
    expect(all("higher" not in line for line in body if line.startswith("Contributor")),
           "Contributor flagged as higher")
    expect("pup" in out.stdout and "--role" in out.stdout, f"no note on how to activate a higher role:\n{out.stdout}")

    urls = env.urls()
    expect(all("api-version=2020-10-01" in u for u in urls), f"a call without the api-version: {urls}")
    for sub in (SUB1, SUB2):
        expect(f"{ARM}/subscriptions/{sub}/providers/Microsoft.Authorization/roleEligibilityScheduleInstances"
               "?api-version=2020-10-01&$filter=asTarget()" in urls, f"no eligibility listing for {sub}: {urls}")
    expect(not any("33333333" in u for u in urls), "a disabled subscription was listed")
    policy_calls = [u for u in urls if "roleManagementPolicyAssignments" in u]
    expect(len(policy_calls) == len(set(policy_calls)), f"a scope's policy was read twice: {policy_calls}")
    env.expect_read_only()


def test_list_follows_next_link_pages(tmp: Path) -> None:
    env = Env(tmp, page_size=2)
    out = env.run("list")
    ok(out)
    expect("Reader" in out.stdout and "Role Based Access Control Administrator" in out.stdout,
           f"later pages were not read:\n{out.stdout}")
    expect(any("$skiptoken=" in u for u in env.urls()), "nextLink was not followed")
    env.expect_read_only()


def test_list_subscription_flag_limits_it(tmp: Path) -> None:
    env = Env(tmp)
    out = env.run("list", "--subscription", SUB2)
    ok(out)
    expect("rg-x" in out.stdout and "rg-app-dev" not in out.stdout, f"--subscription ignored:\n{out.stdout}")
    expect(not any(SUB1 in u for u in env.urls()), f"SUB1 queried: {env.urls()}")


def test_list_with_nothing_eligible_says_so(tmp: Path) -> None:
    env = Env(tmp, eligibilities={})
    out = env.run("list")
    ok(out)
    expect("No eligible" in out.stdout, f"empty list output:\n{out.stdout}")


def test_list_arm_error_names_code_and_keeps_going(tmp: Path) -> None:
    errors = {
        f"/subscriptions/{SUB2}/providers/Microsoft.Authorization/roleEligibilityScheduleInstances":
            {"http": "Forbidden", "code": "AuthorizationFailed", "message": "The client may not read this."},
        "rg-data-dev/providers/Microsoft.Authorization/roleManagementPolicyAssignments":
            {"http": "Forbidden", "code": "AuthorizationFailed", "message": "No policy read for you."},
    }
    env = Env(tmp, errors=errors)
    out = env.run("list")
    ok(out, 1)
    expect("AuthorizationFailed" in out.stderr and "The client may not read this." in out.stderr,
           f"ARM error not passed on:\n{out.stderr}")
    expect("Data Sub" in out.stderr or SUB2 in out.stderr, f"error does not say which subscription:\n{out.stderr}")
    expect("rg-app-dev" in out.stdout, f"the readable subscription was not listed:\n{out.stdout}")
    data = [line for line in out.stdout.splitlines() if "rg-data-dev" in line]
    expect(data and "unknown" in data[0], f"unreadable policy not shown as unknown: {data}")
    expect("ERROR: Forbidden(" not in out.stderr, f"raw az output leaked:\n{out.stderr}")


# ---- status ----------------------------------------------------------------

def active_state(end: datetime) -> dict[str, list[dict]]:
    app = rg(SUB1, "rg-app-dev")
    return {
        sub_scope(SUB1): [
            assignment("Contributor", app, 1, iso_z(end), linked=True),  # the activation
            assignment("Reader", sub_scope(SUB1), 2, None, linked=False),  # permanent
            # assignmentType says Activated, but nothing links it to an eligibility (F4)
            assignment("Owner", sub_scope(SUB1), 3, None, linked=False, assignment_type="Activated"),
            # linked but with no end: not a time-bound activation
            assignment("User Access Administrator", app, 4, None, linked=True),
        ],
        sub_scope(SUB2): [],
    }


def test_status_shows_only_activations_with_end_and_time_left(tmp: Path) -> None:
    end = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(hours=3, seconds=40)
    env = Env(tmp, active=active_state(end))
    out = env.run("status")
    ok(out)
    header, body = rows(out.stdout, "ROLE")
    for col in ("ROLE", "SCOPE", "ENDS", "LEFT"):
        expect(col in header, f"header lacks {col}: {header}")
    expect_aligned(header, body)
    expect(len(body) == 1, f"expected exactly one activation:\n{out.stdout}")
    line = body[0]
    expect(line.startswith("Contributor") and "Dev Sub / rg-app-dev" in line, f"activation row: {line}")
    expect(end.strftime("%Y-%m-%d %H:%M") + " UTC" in line, f"end time with zone missing: {line}")
    expect("3h 0m" in line, f"time left missing: {line}")
    for absent in ("Reader", "Owner", "User Access Administrator"):
        expect(absent not in out.stdout, f"{absent} shown as active:\n{out.stdout}")
    env.expect_read_only()
    urls = env.urls()
    expect(f"{ARM}/subscriptions/{SUB1}/providers/Microsoft.Authorization/roleAssignmentScheduleInstances"
           "?api-version=2020-10-01&$filter=asTarget()" in urls, f"no assignment listing: {urls}")


def test_status_end_time_names_the_local_zone(tmp: Path) -> None:
    end = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(hours=2, seconds=40)
    env = Env(tmp, active=active_state(end))
    out = env.run("status", env={"TZ": "Europe/Amsterdam"})
    ok(out)
    local = end.astimezone(ZoneInfo("Europe/Amsterdam"))
    expect(local.strftime("%Y-%m-%d %H:%M %Z") in out.stdout, f"no Amsterdam time in:\n{out.stdout}")


def test_status_with_nothing_active_says_so(tmp: Path) -> None:
    env = Env(tmp, active={sub_scope(SUB1): [assignment("Reader", sub_scope(SUB1), 2, None, linked=False)]})
    out = env.run("status")
    ok(out)
    expect("No PIM activations" in out.stdout, f"nothing-active output:\n{out.stdout}")
    env.expect_read_only()


def test_status_skips_an_activation_that_has_ended(tmp: Path) -> None:
    ended = datetime.now(timezone.utc) - timedelta(minutes=5)
    env = Env(tmp, active=active_state(ended))
    out = env.run("status")
    ok(out)
    expect("No PIM activations" in out.stdout, f"an ended activation was shown:\n{out.stdout}")


# ---- az failures -----------------------------------------------------------

def test_not_logged_in_says_run_az_login(tmp: Path) -> None:
    env = Env(tmp, not_logged_in=True)
    for args in (("status", "--subscription", SUB1), ("status",), ("list",)):
        out = env.run(*args)
        ok(out, 1)
        expect("run az login" in out.stderr.lower(), f"pim {' '.join(args)}: no 'run az login':\n{out.stderr}")
    env.expect_read_only()


def test_expired_login_says_run_az_login(tmp: Path) -> None:
    env = Env(tmp, token_expired=True)
    for args in (("status",), ("list",)):
        out = env.run(*args)
        ok(out, 1)
        expect("run az login" in out.stderr.lower(), f"pim {' '.join(args)}: no 'run az login':\n{out.stderr}")
        expect("AADSTS" not in out.stderr or len(out.stderr) < 400, f"raw az output:\n{out.stderr}")
    rests = [c for c in env.calls() if c["argv"][:1] == ["rest"]]
    expect(len(rests) == 2, f"pim kept calling az after a login failure: {rests}")
    env.expect_read_only()


def test_az_missing_says_how_to_install(tmp: Path) -> None:
    env = Env(tmp)
    nobin = tmp / "nobin"
    nobin.mkdir()
    git = shutil.which("git")
    expect(git is not None, "git is needed for this test")
    (nobin / "git").symlink_to(git)
    out = env.run("status", env={"PATH": str(nobin)})
    ok(out, 1)
    expect("az" in out.stderr and "18-azure-cli.sh" in out.stderr, f"az-missing message:\n{out.stderr}")

# ---- up / pup --------------------------------------------------------------

REQUESTS = "/providers/Microsoft.Authorization/roleAssignmentScheduleRequests/"
GUID_RE = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"


def subdir(tmp: Path, name: str) -> Path:
    """A fresh directory for a second Env in the same test."""
    path = tmp / name
    path.mkdir()
    return path


def puts(env: Env) -> list[dict]:
    """Every PUT the fake saw, with its body parsed and the request scope split out."""
    found = []
    for call in env.calls():
        if call.get("method") != "PUT":
            continue
        path = call["url"].split("?")[0][len(ARM):]
        scope, _, name = path.partition(REQUESTS)
        found.append({"url": call["url"], "scope": scope, "name": name,
                      "props": json.loads(call["body"])["properties"]})
    return found


def put_at(env: Env, scope: str) -> dict:
    found = [p for p in puts(env) if p["scope"].lower() == scope.lower()]
    expect(len(found) == 1, f"expected one PUT at {scope}, got {[p['scope'] for p in puts(env)]}")
    return found[0]


def line_for(out: subprocess.CompletedProcess[str], rg_name: str) -> str:
    found = [line for line in out.stdout.splitlines() if f"/ {rg_name}:" in line]
    expect(len(found) == 1, f"expected one result line for {rg_name}:\n{out.stdout}")
    return found[0]


def expect_activation_body(put: dict, linked_n: int, duration: str, justification: str,
                           role: str = "Contributor") -> None:
    props = put["props"]
    expect(re.fullmatch(GUID_RE, put["name"]) is not None, f"request name is not a GUID: {put['name']}")
    expect("api-version=2020-10-01" in put["url"], f"PUT without the api-version: {put['url']}")
    expect(props["requestType"] == "SelfActivate", f"requestType: {props}")
    expect(props["principalId"] == PRINCIPAL, f"principalId: {props}")
    expect(props["roleDefinitionId"] == role_id(sub_of(put["scope"]), role), f"roleDefinitionId: {props}")
    expect(props["linkedRoleEligibilityScheduleId"] == schedule_guid(linked_n),
           f"linked eligibility is not the bare GUID of eligibility {linked_n}: {props}")
    expect(props["justification"] == justification, f"justification: {props}")
    expect(props["scheduleInfo"] == {"startDateTime": None, "expiration": {
        "type": "AfterDuration", "endDateTime": None, "duration": duration}}, f"scheduleInfo: {props}")


def test_pup_with_config_activates_contributor_on_each_rg_at_the_policy_max(tmp: Path) -> None:
    env = Env(tmp, active={sub_scope(SUB1): []})
    deep = env.git_repo(CONFIG)
    out = env.run(cwd=deep, script=PUP)
    ok(out)
    expect(len(puts(env)) == 2, f"expected two PUTs: {puts(env)}")
    # each RG's own policy maximum: 8h on rg-app-dev, 4h on rg-data-dev
    expect_activation_body(put_at(env, rg(SUB1, "rg-app-dev")), 1, "PT8H", "dev")
    expect_activation_body(put_at(env, rg(SUB1, "rg-data-dev")), 2, "PT4H", "dev")
    for name, left in (("rg-app-dev", "8h 0m"), ("rg-data-dev", "4h 0m")):
        line = line_for(out, name)
        expect(line.startswith("Contributor on Dev Sub / " + name) and "activated until" in line
               and " UTC " in line and f"({left} left)" in line, f"result line: {line}")
    expect("2 of 2" in out.stdout, f"no summary:\n{out.stdout}")

    # the same again: both are active now (the fake recorded them), so nothing is sent
    env.log.write_text("")
    again = env.run(cwd=deep, script=PUP)
    ok(again)
    expect(puts(env) == [], f"a second pup sent requests: {puts(env)}")
    for name in ("rg-app-dev", "rg-data-dev"):
        expect("already active" in line_for(again, name), f"second run:\n{again.stdout}")


def test_justification_and_duration_flags_change_the_body(tmp: Path) -> None:
    env = Env(tmp, active={sub_scope(SUB1): []})
    deep = env.git_repo(CONFIG.replace('justification = "dev"', 'justification = "from config"'))
    ok(env.run("up", cwd=deep))
    for name, n in (("rg-app-dev", 1), ("rg-data-dev", 2)):
        expect_activation_body(put_at(env, rg(SUB1, name)), n, "PT8H" if n == 1 else "PT4H", "from config")
    env.log.write_text("")
    env.state.write_text(json.dumps({**json.loads(env.state.read_text()), "active": {}}))
    out = env.run("up", "-j", "fix deploy", "--duration", "1h30m", cwd=deep)
    ok(out)
    for name, n in (("rg-app-dev", 1), ("rg-data-dev", 2)):
        expect_activation_body(put_at(env, rg(SUB1, name)), n, "PT1H30M", "fix deploy")
    expect("(1h 30m left)" in line_for(out, "rg-app-dev"), f"time left:\n{out.stdout}")


def test_dry_run_prints_the_requests_and_sends_nothing(tmp: Path) -> None:
    env = Env(tmp, active={sub_scope(SUB1): []})
    deep = env.git_repo(CONFIG)
    out = env.run("--dry-run", "-j", "look only", cwd=deep, script=PUP)
    ok(out)
    env.expect_read_only()
    for name, duration, n in (("rg-app-dev", "PT8H", 1), ("rg-data-dev", "PT4H", 2)):
        url = re.search(rf"PUT ({re.escape(ARM + rg(SUB1, name) + REQUESTS)}{GUID_RE}\?api-version=2020-10-01)",
                        out.stdout)
        expect(url is not None, f"no PUT line for {name}:\n{out.stdout}")
        body_text = out.stdout[url.end():].split("\n\n")[0]
        start = body_text.index("{")
        body = json.loads(body_text[start:body_text.rindex("}") + 1])
        expect_activation_body({"url": url[1], "scope": rg(SUB1, name), "name": url[1].split(REQUESTS)[1][:36],
                                "props": body["properties"]}, n, duration, "look only")
    expect("nothing sent" in out.stdout.lower() or "nothing was sent" in out.stdout.lower(),
           f"dry run does not say nothing was sent:\n{out.stdout}")


def test_already_active_scope_is_skipped_with_its_time_left(tmp: Path) -> None:
    end = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(hours=3, seconds=40)
    active = {sub_scope(SUB1): [assignment("Contributor", rg(SUB1, "rg-app-dev"), 1, iso_z(end), linked=True)]}
    env = Env(tmp, active=active)
    deep = env.git_repo(CONFIG)
    out = env.run(cwd=deep, script=PUP)
    ok(out)
    line = line_for(out, "rg-app-dev")
    expect("already active" in line and "3h 0m left" in line, f"skip line: {line}")
    expect([p["scope"] for p in puts(env)] == [rg(SUB1, "rg-data-dev")], f"PUTs: {puts(env)}")

    # an activation at the subscription covers every RG in it
    sub_wide = {sub_scope(SUB1): [assignment("Contributor", sub_scope(SUB1), 8, iso_z(end), linked=True)]}
    env2 = Env(subdir(tmp, "two"), active=sub_wide)
    out = env2.run("up", "--subscription", SUB1, "--rg", "rg-app-dev", "--rg", "rg-data-dev")
    ok(out)
    expect(puts(env2) == [], f"an RG covered by a subscription activation was activated: {puts(env2)}")
    for name in ("rg-app-dev", "rg-data-dev"):
        expect("already active" in line_for(out, name) and "Dev Sub" in line_for(out, name), out.stdout)


def with_subscription_contributor(n: int = 8) -> dict:
    """The default state plus a Contributor eligibility on the whole of Dev Sub,
    and its policy (6h) at the subscription only: no RG-level policy for rg-new."""
    elig = eligibilities()
    elig[sub_scope(SUB1)].append(eligibility("Contributor", sub_scope(SUB1), n))
    pol = policies()
    pol[sub_scope(SUB1)].append(policy("Contributor", sub_scope(SUB1), "PT6H"))
    return {"eligibilities": elig, "policies": pol, "active": {sub_scope(SUB1): []}}


def test_rg_covered_only_by_a_subscription_eligibility_is_activated_at_the_rg(tmp: Path) -> None:
    env = Env(tmp, **with_subscription_contributor())
    out = env.run("up", "--subscription", SUB1, "--rg", "rg-new", "--rg", "rg-app-dev")
    ok(out)
    # rg-new: linked to the subscription eligibility, sent at the RG, the subscription's 6h policy
    expect_activation_body(put_at(env, rg(SUB1, "rg-new")), 8, "PT6H", "dev")
    # rg-app-dev has its own eligibility: that one wins over the subscription's
    expect_activation_body(put_at(env, rg(SUB1, "rg-app-dev")), 1, "PT8H", "dev")
    expect(not any(p["scope"].lower() == sub_scope(SUB1).lower() for p in puts(env)),
           f"a request was sent at the subscription: {puts(env)}")
    notes = out.stdout.split(line_for(out, "rg-new"))[1].split("\n")[1]
    expect("eligible at subscription Dev Sub" in notes and "rg-new only" in notes,
           f"output does not name the subscription eligibility:\n{out.stdout}")
    expect("eligible at subscription" not in out.stdout.split(line_for(out, "rg-app-dev"))[1].split("\n")[1],
           f"rg-app-dev wrongly says it used the subscription eligibility:\n{out.stdout}")


def test_higher_roles_get_a_notice_and_are_not_activated(tmp: Path) -> None:
    env = Env(tmp, active={sub_scope(SUB1): []})
    deep = env.git_repo(CONFIG)
    out = env.run(cwd=deep, script=PUP)
    ok(out)
    roles = {p["props"]["roleDefinitionId"].rsplit("/", 1)[1] for p in puts(env)}
    expect(roles == {ROLES["Contributor"]}, f"a role other than Contributor was activated: {roles}")
    notice = [line for line in out.stdout.splitlines() if "not activated" in line.lower()]
    expect(len(notice) == 1, f"expected one notice line:\n{out.stdout}")
    for name in ("Owner on Dev Sub", "User Access Administrator on Dev Sub / rg-app-dev",
                 "Role Based Access Control Administrator on Dev Sub / rg-app-dev", "--role Owner"):
        expect(name in notice[0], f"notice lacks {name!r}: {notice[0]}")
    expect("rg-x" not in notice[0] and "Reader" not in notice[0], f"notice names an unrelated role: {notice[0]}")

    # naming Owner activates it (at the RG, from the subscription eligibility, its 1-day
    # policy) and drops it from the notice
    env.log.write_text("")
    out = env.run("up", "--role", "owner", "--rg", "rg-app-dev", cwd=deep)
    ok(out)
    expect_activation_body(put_at(env, rg(SUB1, "rg-app-dev")), 3, "PT24H", "dev", role="Owner")
    expect(line_for(out, "rg-app-dev").startswith("Owner on"), out.stdout)
    notice = [line for line in out.stdout.splitlines() if "not activated" in line.lower()]
    expect(notice and "Owner on" not in notice[0] and "User Access Administrator" in notice[0], f"notice: {notice}")


def mfa_error() -> dict:
    return {"http": "Bad Request", "code": "RoleAssignmentRequestPolicyValidationFailed",
            "message": 'The following policy rules failed: ["MfaRule"]'}


def test_mfa_error_prints_the_relogin_command_and_others_continue(tmp: Path) -> None:
    env = Env(tmp, active={sub_scope(SUB1): []}, errors={f"rg-app-dev{REQUESTS}": mfa_error()})
    deep = env.git_repo(CONFIG)
    out = env.run(cwd=deep, script=PUP)
    ok(out, 1)
    text = out.stdout + out.stderr
    line = line_for(out, "rg-app-dev")
    expect("failed" in line and "MFA" in line, f"MFA line: {line}")
    for needle in ("az logout && az login", "run pup again", "--claims-challenge",
                   "github.com/johnmathews/codespaces-setup/issues/140"):
        expect(needle in text, f"MFA message lacks {needle!r}:\n{text}")
    expect("{" not in text.split("Dev Sub / rg-app-dev")[1].split("\n")[0], f"raw JSON leaked: {line}")
    expect("activated until" in line_for(out, "rg-data-dev"), f"rg-data-dev not activated:\n{out.stdout}")
    expect("1 failed" in out.stdout, f"summary does not count the failure:\n{out.stdout}")


def test_policy_rule_errors_each_get_one_plain_line(tmp: Path) -> None:
    cases = {
        '["ExpirationRule"]': ("8h",),
        '["JustificationRule"]': ("justification",),
        '["EligibilityRule"]': ("eligib",),
        '["TicketingRule"]': ("ticket",),
    }
    for n, (rule, needles) in enumerate(cases.items()):
        err = {"http": "Bad Request", "code": "RoleAssignmentRequestPolicyValidationFailed",
               "message": f"The following policy rules failed: {rule}"}
        env = Env(subdir(tmp, str(n)), active={},
                  errors={f"rg-app-dev{REQUESTS}": err})
        out = env.run("up", "--subscription", SUB1, "--rg", "rg-app-dev")
        ok(out, 1)
        line = line_for(out, "rg-app-dev")
        for needle in needles:
            expect(needle in line.lower() or needle in line, f"{rule}: line lacks {needle!r}: {line}")
        expect("policy rules failed" not in line and "{" not in line, f"{rule}: raw message: {line}")
    env = Env(subdir(tmp, "other"), active={},
              errors={f"rg-app-dev{REQUESTS}": {"http": "Conflict", "code": "SomethingNew",
                                                "message": "A thing pim has never seen."}})
    out = env.run("up", "--subscription", SUB1, "--rg", "rg-app-dev")
    ok(out, 1)
    line = line_for(out, "rg-app-dev")
    expect("SomethingNew" in line and "A thing pim has never seen." in line, f"unknown code: {line}")


def test_role_assignment_exists_is_skipped_not_failed(tmp: Path) -> None:
    err = {"http": "Conflict", "code": "RoleAssignmentExists", "message": "The Role assignment already exists."}
    env = Env(tmp, active={}, errors={f"rg-app-dev{REQUESTS}": err})
    out = env.run("up", "--subscription", SUB1, "--rg", "rg-app-dev", "--rg", "rg-data-dev")
    ok(out)
    expect("already active" in line_for(out, "rg-app-dev"), f"exists line:\n{out.stdout}")
    expect("failed" not in out.stdout.lower().replace("0 failed", ""), f"exists counted as a failure:\n{out.stdout}")


def test_pending_approval_is_not_done_and_exits_1(tmp: Path) -> None:
    env = Env(tmp, active={}, put_status={"rg-app-dev": "PendingApproval"})
    out = env.run("up", "--subscription", SUB1, "--rg", "rg-app-dev", "--rg", "rg-data-dev")
    ok(out, 1)
    line = line_for(out, "rg-app-dev")
    expect("waiting for approval" in line and "activated until" not in line, f"pending line: {line}")
    expect("activated until" in line_for(out, "rg-data-dev"), out.stdout)

    env2 = Env(subdir(tmp, "two"), active={}, put_status="Denied")
    out = env2.run("up", "--subscription", SUB1, "--rg", "rg-app-dev")
    ok(out, 1)
    expect("Denied" in line_for(out, "rg-app-dev"), f"other status not passed on:\n{out.stdout}")


def test_duration_over_the_policy_max_is_a_usage_error_naming_both(tmp: Path) -> None:
    env = Env(tmp, active={})
    deep = env.git_repo(CONFIG)
    out = env.run("--duration", "6h", cwd=deep, script=PUP)
    ok(out, 2)
    expect("6h" in out.stderr and "4h" in out.stderr and "rg-data-dev" in out.stderr,
           f"over-max message does not name both values and the RG:\n{out.stderr}")
    expect(puts(env) == [], f"a request was sent despite the usage error: {puts(env)}")


def test_no_scopes_shows_what_is_eligible_and_exits_2_without_a_put(tmp: Path) -> None:
    env = Env(tmp, active={})
    out = env.run("up")  # outside a git repo: no config, no --rg
    ok(out, 2)
    expect("rg-app-dev" in out.stdout and "Contributor" in out.stdout, f"eligible roles not shown:\n{out.stdout}")
    expect("--rg" in out.stderr and ".azure-pim.toml" in out.stderr, f"missing-scope line:\n{out.stderr}")
    expect(puts(env) == [], f"PUT without scopes: {puts(env)}")

    out = env.run("up", "--subscription", SUB2)  # a subscription alone names no resource group
    ok(out, 2)
    expect("--rg" in out.stderr and "Data Sub" in out.stderr and "rg-x" in out.stdout,
           f"--subscription alone:\n{out.stdout}{out.stderr}")
    deep = env.git_repo(CONFIG)
    out = env.run("--subscription", SUB2, cwd=deep, script=PUP)  # the config names none in SUB2
    ok(out, 2)
    expect("--rg" in out.stderr, f"--subscription outside the config:\n{out.stderr}")
    env.expect_read_only()


def test_rg_without_an_eligibility_fails_and_the_others_go_on(tmp: Path) -> None:
    env = Env(tmp, active={})
    out = env.run("up", "--subscription", SUB2, "--rg", "rg-none", "--rg", "rg-x")
    ok(out, 1)
    line = line_for(out, "rg-none")
    expect("failed" in line and "no eligible Contributor" in line and "pim list" in line, f"no-eligibility line: {line}")
    expect_activation_body(put_at(env, rg(SUB2, "rg-x")), 7, "PT8H", "dev")
    expect(len(puts(env)) == 1, f"PUTs: {puts(env)}")


def test_ticketing_policy_fails_that_rg_without_a_request(tmp: Path) -> None:
    pol = policies()
    pol[rg(SUB1, "rg-data-dev")] = [policy("Contributor", rg(SUB1, "rg-data-dev"), "PT4H",
                                           enabled=("Justification", "Ticketing"))]
    env = Env(tmp, active={}, policies=pol)
    deep = env.git_repo(CONFIG)
    out = env.run(cwd=deep, script=PUP)
    ok(out, 1)
    expect("ticket" in line_for(out, "rg-data-dev").lower(), f"ticketing line:\n{out.stdout}")
    expect([p["scope"] for p in puts(env)] == [rg(SUB1, "rg-app-dev")], f"PUTs: {puts(env)}")


def test_mfa_and_approval_policies_still_send_the_request(tmp: Path) -> None:
    pol = policies()
    pol[rg(SUB1, "rg-data-dev")] = [policy("Contributor", rg(SUB1, "rg-data-dev"), "PT4H",
                                           enabled=("MultiFactorAuthentication", "Justification"), approval=True)]
    env = Env(tmp, active={}, policies=pol)
    deep = env.git_repo(CONFIG)
    ok(env.run(cwd=deep, script=PUP))
    expect(len(puts(env)) == 2, f"PUTs: {puts(env)}")


def test_unreadable_policy_max_fails_unless_a_duration_is_given(tmp: Path) -> None:
    pol = policies()
    pol[rg(SUB1, "rg-data-dev")] = [policy("Reader", rg(SUB1, "rg-data-dev"), "PT8H")]  # none for Contributor
    env = Env(tmp, active={}, policies=pol)
    out = env.run("up", "--subscription", SUB1, "--rg", "rg-data-dev", "--rg", "rg-app-dev")
    ok(out, 1)
    line = line_for(out, "rg-data-dev")
    expect("failed" in line and "--duration" in line, f"unknown-max line: {line}")
    expect([p["scope"] for p in puts(env)] == [rg(SUB1, "rg-app-dev")], f"PUTs: {puts(env)}")

    env.log.write_text("")
    env.state.write_text(json.dumps({**json.loads(env.state.read_text()), "active": {}}))
    out = env.run("up", "--subscription", SUB1, "--rg", "rg-data-dev", "--duration", "2h")
    ok(out)
    expect_activation_body(put_at(env, rg(SUB1, "rg-data-dev")), 2, "PT2H", "dev")


def test_help_says_what_up_does_and_its_exit_codes(tmp: Path) -> None:
    env = Env(tmp)
    out = env.run("up", "--help")
    ok(out)
    for needle in ("subscription is activated on the resource group only", "never activated unless --role"):
        expect(needle in " ".join(out.stdout.split()), f"pim up --help lacks {needle!r}:\n{out.stdout}")
    expect("waits for approval" in env.run("--help").stdout, "help does not say a pending approval exits 1")


# ---- down ------------------------------------------------------------------

def soon() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0) + timedelta(hours=3, seconds=40)


def down_state(*extra: dict) -> dict[str, list[dict]]:
    """Activations on Dev Sub: Contributor on both config RGs, an Owner on
    rg-app-dev and a Contributor on rg-other (neither named by the config), a
    permanent Reader, and one already ended."""
    end = iso_z(soon())
    past = iso_z(datetime.now(timezone.utc).replace(microsecond=0) - timedelta(hours=1))
    return {sub_scope(SUB1): [
        assignment("Contributor", rg(SUB1, "rg-app-dev"), 1, end, linked=True),
        assignment("Contributor", rg(SUB1, "rg-data-dev"), 2, end, linked=True),
        assignment("Owner", rg(SUB1, "rg-app-dev"), 3, end, linked=True),
        assignment("Contributor", rg(SUB1, "rg-other"), 4, end, linked=True),
        assignment("Reader", sub_scope(SUB1), 5, None, linked=False),
        assignment("Contributor", rg(SUB1, "rg-old"), 6, past, linked=True),
        *extra,
    ], sub_scope(SUB2): []}


def remaining(env: Env) -> list[tuple[str, str]]:
    """(role, scope) of every instance still in the fake's active list."""
    found = []
    for items in json.loads(env.state.read_text())["active"].values():
        for item in items:
            p = item["properties"]
            found.append((p["expandedProperties"]["roleDefinition"]["displayName"], p["scope"]))
    return found


def expect_deactivation_body(put: dict, role: str = "Contributor") -> None:
    props = put["props"]
    expect(re.fullmatch(GUID_RE, put["name"]) is not None, f"request name is not a GUID: {put['name']}")
    expect("api-version=2020-10-01" in put["url"], f"PUT without the api-version: {put['url']}")
    expect(props == {"principalId": PRINCIPAL, "roleDefinitionId": role_id(sub_of(put["scope"]), role),
                     "requestType": "SelfDeactivate"}, f"deactivation body: {props}")


def test_down_deactivates_only_the_config_rgs_of_the_role(tmp: Path) -> None:
    env = Env(tmp, active=down_state())
    deep = env.git_repo(CONFIG)
    out = env.run("down", cwd=deep)
    ok(out)
    expect(sorted(p["scope"] for p in puts(env)) == sorted([rg(SUB1, "rg-app-dev"), rg(SUB1, "rg-data-dev")]),
           f"PUT scopes: {[p['scope'] for p in puts(env)]}")
    for name in ("rg-app-dev", "rg-data-dev"):
        expect_deactivation_body(put_at(env, rg(SUB1, name)))
        line = line_for(out, name)
        expect(line.startswith(f"Contributor on Dev Sub / {name}") and "deactivated" in line, f"line: {line}")
    # everything else is still active: the Owner, the other RG, the permanent Reader
    expect(sorted(remaining(env)) == sorted([
        ("Owner", rg(SUB1, "rg-app-dev")), ("Contributor", rg(SUB1, "rg-other")),
        ("Reader", sub_scope(SUB1)), ("Contributor", rg(SUB1, "rg-old"))]), f"left active: {remaining(env)}")
    expect("2 of 2" in out.stdout, f"no summary:\n{out.stdout}")


def test_down_flags_override_the_config_and_role_picks_the_role(tmp: Path) -> None:
    env = Env(tmp, active=down_state())
    deep = env.git_repo(CONFIG)
    out = env.run("down", "--subscription", SUB1, "--rg", "rg-other", cwd=deep)
    ok(out)
    expect([p["scope"] for p in puts(env)] == [rg(SUB1, "rg-other")], f"PUTs: {puts(env)}")
    expect_deactivation_body(puts(env)[0])
    env.log.write_text("")
    out = env.run("down", "--role", "Owner", cwd=deep)  # the config's RGs, the Owner role
    ok(out)
    expect([p["scope"] for p in puts(env)] == [rg(SUB1, "rg-app-dev")], f"PUTs: {puts(env)}")
    expect_deactivation_body(puts(env)[0], "Owner")
    expect("nothing to deactivate" in line_for(out, "rg-data-dev"), f"rg-data-dev has no Owner:\n{out.stdout}")
    expect(("Contributor", rg(SUB1, "rg-app-dev")) in remaining(env), "the Contributor was ended too")


def test_down_dry_run_prints_the_requests_and_sends_nothing(tmp: Path) -> None:
    env = Env(tmp, active=down_state())
    deep = env.git_repo(CONFIG)
    before = env.state.read_text()
    out = env.run("down", "--dry-run", cwd=deep)
    ok(out)
    env.expect_read_only()
    expect(env.state.read_text() == before, "a dry run changed the fake's state")
    for name in ("rg-app-dev", "rg-data-dev"):
        found = re.search(rf"PUT ({re.escape(ARM + rg(SUB1, name) + REQUESTS)}{GUID_RE}\?api-version=2020-10-01)",
                          out.stdout)
        expect(found is not None, f"no PUT line for {name}:\n{out.stdout}")
        text = out.stdout[found.end():].split("\n\n")[0]
        body = json.loads(text[text.index("{"):text.rindex("}") + 1])
        expect_deactivation_body({"url": found[1], "scope": rg(SUB1, name), "name": found[1].split(REQUESTS)[1][:36],
                                  "props": body["properties"]})
        expect("would deactivate" in line_for(out, name), f"dry-run line:\n{out.stdout}")
    expect("nothing was sent" in out.stdout.lower() or "nothing sent" in out.stdout.lower(),
           f"dry run does not say nothing was sent:\n{out.stdout}")


def test_down_with_nothing_active_says_so_and_exits_0(tmp: Path) -> None:
    env = Env(tmp, active={sub_scope(SUB1): [
        assignment("Contributor", rg(SUB1, "rg-app-dev"), 1,
                   iso_z(datetime.now(timezone.utc) - timedelta(hours=1)), linked=True),  # ended
        assignment("Reader", sub_scope(SUB1), 2, None, linked=False),  # permanent, not PIM
    ]})
    deep = env.git_repo(CONFIG)
    out = env.run("down", cwd=deep)
    ok(out)
    env.expect_read_only()
    for name in ("rg-app-dev", "rg-data-dev"):
        expect("nothing to deactivate" in line_for(out, name), f"line for {name}:\n{out.stdout}")
    expect("Nothing to deactivate" in out.stdout, f"no closing line:\n{out.stdout}")


def test_down_does_not_end_a_subscription_wide_activation_for_an_rg(tmp: Path) -> None:
    env = Env(tmp, active={sub_scope(SUB1): [
        assignment("Contributor", sub_scope(SUB1), 8, iso_z(soon()), linked=True)]})
    out = env.run("down", "--subscription", SUB1, "--rg", "rg-app-dev")
    ok(out, 1)
    line = line_for(out, "rg-app-dev")
    text = " ".join(out.stdout.split())
    expect("not deactivated" in line and "active at subscription Dev Sub" in line, f"skip line:\n{out.stdout}")
    expect("Azure portal" in text and "every resource group" in text, f"no reason or next step:\n{out.stdout}")
    expect(puts(env) == [], f"a request was sent: {puts(env)}")
    expect(remaining(env) == [("Contributor", sub_scope(SUB1))], "the subscription activation was ended")
    expect("1 skipped" in out.stdout, f"summary:\n{out.stdout}")
    # also with a flag-named subscription and no RG-level activation anywhere else
    env.log.write_text("")
    out = env.run("down", "--dry-run", "--subscription", SUB1, "--rg", "rg-data-dev")
    ok(out, 1)
    expect("PUT " not in out.stdout, f"a dry run printed a request for a subscription activation:\n{out.stdout}")


def test_down_with_both_an_rg_and_a_subscription_activation_ends_the_rg_one_and_exits_1(tmp: Path) -> None:
    env = Env(tmp, active={sub_scope(SUB1): [
        assignment("Contributor", sub_scope(SUB1), 8, iso_z(soon()), linked=True),
        assignment("Contributor", rg(SUB1, "rg-app-dev"), 1, iso_z(soon()), linked=True)]})
    out = env.run("down", "--subscription", SUB1, "--rg", "rg-app-dev")
    ok(out, 1)
    expect([p["scope"] for p in puts(env)] == [rg(SUB1, "rg-app-dev")], f"PUTs: {puts(env)}")
    expect(remaining(env) == [("Contributor", sub_scope(SUB1))], f"left: {remaining(env)}")
    line = " ".join(out.stdout.split())
    expect("still active at subscription Dev Sub" in line, f"no warning that access remains:\n{out.stdout}")


def test_down_under_five_minutes_says_so_plainly_and_others_continue(tmp: Path) -> None:
    too_short = {"http": "Bad Request", "code": "ActiveDurationTooShort",
                 "message": "The active duration of the assignment is too short: it must be at least "
                            "5 minutes before it can be deactivated."}
    env = Env(tmp, active=down_state(), errors={f"rg-app-dev{REQUESTS}": too_short})
    deep = env.git_repo(CONFIG)
    out = env.run("down", cwd=deep)
    ok(out, 1)
    line = line_for(out, "rg-app-dev")
    expect("activated less than five minutes ago" in line and "Try again in a few minutes" in line,
           f"five-minute line: {line}")
    expect("ActiveDurationTooShort" not in out.stdout + out.stderr and "{" not in line, f"raw error leaked: {line}")
    expect("deactivated" in line_for(out, "rg-data-dev"), f"the other RG was not ended:\n{out.stdout}")
    expect("1 failed" in out.stdout, f"summary:\n{out.stdout}")
    # the real code is not documented: a message about five minutes is enough
    env2 = Env(subdir(tmp, "two"), active=down_state(), errors={f"rg-app-dev{REQUESTS}": {
        "http": "Bad Request", "code": "SomethingElse", "message": "Cannot deactivate within five minutes."}})
    out = env2.run("down", "--subscription", SUB1, "--rg", "rg-app-dev")
    ok(out, 1)
    expect("activated less than five minutes ago" in out.stdout, f"message match:\n{out.stdout}")


def test_down_other_azure_errors_name_the_code_and_message(tmp: Path) -> None:
    env = Env(tmp, active=down_state(), errors={f"rg-app-dev{REQUESTS}": {
        "http": "Forbidden", "code": "AuthorizationFailed", "message": "You may not end this."}})
    out = env.run("down", "--subscription", SUB1, "--rg", "rg-app-dev")
    ok(out, 1)
    line = line_for(out, "rg-app-dev")
    expect("AuthorizationFailed" in line and "You may not end this." in line and "five minutes" not in line,
           f"error line: {line}")
    expect("ERROR: Forbidden(" not in out.stderr + out.stdout, "raw az output leaked")


def test_down_without_resource_groups_is_a_usage_error_and_sends_nothing(tmp: Path) -> None:
    env = Env(tmp, active=down_state())
    out = env.run("down")  # no config, no flags
    ok(out, 2)
    expect("pim down needs resource groups" in out.stderr and "--rg" in out.stderr, f"stderr:\n{out.stderr}")
    env.expect_read_only()
    env2 = Env(subdir(tmp, "two"), active=down_state())
    out = env2.run("down", "--subscription", SUB1)  # a subscription alone is not a scope
    ok(out, 2)
    env2.expect_read_only()


def test_pup_then_down_then_status_shows_nothing(tmp: Path) -> None:
    env = Env(tmp, active={sub_scope(SUB1): []})
    deep = env.git_repo(CONFIG)
    ok(env.run(cwd=deep, script=PUP))
    status = env.run("status", cwd=deep)
    ok(status)
    expect("rg-app-dev" in status.stdout and "rg-data-dev" in status.stdout, f"not active after pup:\n{status.stdout}")
    down = env.run("down", cwd=deep)
    ok(down)
    expect(remaining(env) == [], f"still active: {remaining(env)}")
    status = env.run("status", cwd=deep)
    ok(status)
    expect("rg-app-dev" not in status.stdout and "rg-data-dev" not in status.stdout,
           f"status still shows them:\n{status.stdout}")
    again = env.run("down", cwd=deep)  # nothing left: a second down is a no-op
    ok(again)
    expect("nothing to deactivate" in again.stdout, f"second down:\n{again.stdout}")


def test_down_help_says_what_it_does_and_its_exit_codes(tmp: Path) -> None:
    env = Env(tmp)
    text = " ".join(env.run("down", "--help").stdout.split())
    for needle in ("subscription", "Azure portal", "five minutes"):
        expect(needle in text, f"pim down --help lacks {needle!r}:\n{text}")
    full = " ".join(env.run("--help").stdout.split())
    expect("down: every resource group asked for is inactive" in full, "top-level help lacks down's exit codes")


# ---- review fixes ----------------------------------------------------------

def load_pim() -> object:
    """bin/pim as a module, for the few checks that can't be reached end to end."""
    import importlib.machinery
    import importlib.util
    loader = importlib.machinery.SourceFileLoader("pim_under_test", str(PIM))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    sys.modules[loader.name] = module  # dataclasses look their module up here
    sys.dont_write_bytecode = True  # no bin/__pycache__: bin/ is installed as it is
    loader.exec_module(module)
    return module


BAD_RG_NAMES = ["..", ".", "a/b", "rg-app-dev.", "x" * 91, "rg?x"]


def test_rg_flag_with_a_path_trick_is_a_usage_error_and_sends_nothing(tmp: Path) -> None:
    env = Env(tmp, active=down_state())
    for name in BAD_RG_NAMES:
        for args in (("up", "--subscription", SUB1, "--rg", name),
                     ("up", "--dry-run", "--subscription", SUB1, "--rg", name),
                     # Owner is eligible on the whole subscription, which "covers" a/.. too
                     ("up", "--dry-run", "--role", "Owner", "--subscription", SUB1, "--rg", name),
                     ("down", "--subscription", SUB1, "--rg", name),
                     ("down", "--dry-run", "--subscription", SUB1, "--rg", name)):
            out = env.run(*args)
            ok(out, 2)
            expect(name in out.stderr and "90" in out.stderr and "period" in out.stderr,
                   f"{args}: message does not name the value and the rule:\n{out.stderr}")
    expect(env.calls() == [], f"a bad --rg still called az: {env.calls()}")
    # names Azure allows still pass: dots inside, parentheses, underscores
    out = env.run("up", "--dry-run", "--subscription", SUB1, "--rg", "rg.(a)_b-1")
    expect(out.returncode != 2, f"a valid name was refused:\n{out.stderr}")
    env.expect_read_only()


def test_config_rg_with_a_path_trick_is_a_config_error(tmp: Path) -> None:
    for n, name in enumerate(BAD_RG_NAMES):
        env = Env(subdir(tmp, str(n)), active=down_state())
        deep = env.git_repo(f'[[scope]]\nsubscription = "{SUB1}"\nresource_groups = ["rg-app-dev", {json.dumps(name)}]\n')
        for args in (("--dry-run",), ()):
            out = env.run(*args, cwd=deep, script=PUP)
            ok(out, 2)
            expect(".azure-pim.toml" in out.stderr and name in out.stderr and "period" in out.stderr,
                   f"{name!r}: config error lacks the file, the value or the rule:\n{out.stderr}")
        ok(env.run("down", cwd=deep), 2)
        expect(env.calls() == [], f"{name!r}: a bad config still called az: {env.calls()}")


def test_request_scope_guard_refuses_anything_but_a_resource_group(tmp: Path) -> None:
    pim = load_pim()
    good = [rg(SUB1, "rg-app-dev"), rg(SUB1, "RG.(x)_1"), f"/subscriptions/{SUB1.upper()}/resourcegroups/a"]
    bad = [rg(SUB1, ".."), rg(SUB1, "a/b"), rg(SUB1, "a."), sub_scope(SUB1), "/subscriptions/x/resourceGroups/a",
           rg(SUB1, "a") + "/", rg(SUB1, "a") + "/providers/x", "", "/"]
    for scope in good:
        expect(pim.is_resource_group_scope(scope), f"refused a resource group scope: {scope}")
    for scope in bad:
        expect(not pim.is_resource_group_scope(scope), f"accepted a scope that is not one resource group: {scope}")


def test_higher_role_in_the_config_is_a_config_error(tmp: Path) -> None:
    for n, role in enumerate(("Owner", "User Access Administrator", "role based access control administrator")):
        env = Env(subdir(tmp, str(n)), active={sub_scope(SUB1): []})
        deep = env.git_repo(CONFIG.replace('role = "Contributor"', f'role = "{role}"'))
        for args in ((), ("--dry-run",)):
            out = env.run(*args, cwd=deep, script=PUP)
            ok(out, 2)
            expect(role in out.stderr and "--role" in out.stderr and ".azure-pim.toml" in out.stderr,
                   f"{role}: config error does not say to use --role:\n{out.stderr}")
        expect(env.calls() == [], f"{role}: a higher role in the config still called az: {env.calls()}")
    # --role on the command line still works, with a config that names no role
    env = Env(subdir(tmp, "flag"), active={sub_scope(SUB1): []})
    deep = env.git_repo(CONFIG.replace('role = "Contributor"\n', ""))
    out = env.run("--role", "Owner", "--rg", "rg-app-dev", cwd=deep, script=PUP)
    ok(out)
    expect_activation_body(put_at(env, rg(SUB1, "rg-app-dev")), 3, "PT24H", "dev", role="Owner")


def test_down_counts_revoked_and_provisioned_as_ended_and_pending_revocation_as_in_progress(tmp: Path) -> None:
    for status in ("Revoked", "Provisioned"):
        env = Env(subdir(tmp, status), active=down_state(), put_status=status)
        out = env.run("down", "--subscription", SUB1, "--rg", "rg-app-dev")
        ok(out)
        line = line_for(out, "rg-app-dev")
        expect(line.endswith(": deactivated"), f"{status}: line: {line}")
        expect("1 deactivated now" in out.stdout, f"{status}: summary:\n{out.stdout}")
    env = Env(subdir(tmp, "pending"), active=down_state(), put_status="PendingRevocation")
    out = env.run("down", "--subscription", SUB1, "--rg", "rg-app-dev")
    ok(out, 1)
    line = line_for(out, "rg-app-dev")
    expect("not ended yet" in line and "failed" not in line and "pim status" in line, f"pending line: {line}")
    expect("1 requested but not ended yet" in out.stdout, f"summary:\n{out.stdout}")
    expect(("Contributor", rg(SUB1, "rg-app-dev")) in remaining(env), "a pending revocation removed the activation")


def group_state() -> dict:
    """rg-app-dev: a group-inherited Contributor eligibility listed before a direct
    one; rg-data-dev: only a group-inherited one; rg-new: a group one on the RG
    and a direct one on the subscription."""
    group = "77777777-7777-4777-8777-777777777777"
    app, data, new = rg(SUB1, "rg-app-dev"), rg(SUB1, "rg-data-dev"), rg(SUB1, "rg-new")
    elig = eligibilities()
    elig[sub_scope(SUB1)] = [
        eligibility("Contributor", app, 11, member_type="Group", principal=group),
        eligibility("Contributor", app, 1),
        eligibility("Contributor", data, 12, member_type="Inherited", principal=group),
        eligibility("Contributor", new, 13, member_type="Group", principal=group),
        eligibility("Contributor", sub_scope(SUB1), 8),
    ]
    pol = policies()
    pol[sub_scope(SUB1)].append(policy("Contributor", sub_scope(SUB1), "PT6H"))
    return {"eligibilities": elig, "policies": pol, "active": {sub_scope(SUB1): []}}


def test_a_direct_eligibility_is_preferred_to_one_through_a_group(tmp: Path) -> None:
    env = Env(tmp, **group_state())
    deep = env.git_repo(CONFIG)
    out = env.run("--dry-run", cwd=deep, script=PUP)
    env.expect_read_only()
    env.log.write_text("")
    out = env.run(cwd=deep, script=PUP)
    ok(out)  # rg-data-dev is covered by the direct subscription eligibility
    expect_activation_body(put_at(env, rg(SUB1, "rg-app-dev")), 1, "PT8H", "dev")
    expect_activation_body(put_at(env, rg(SUB1, "rg-data-dev")), 8, "PT4H", "dev")
    expect(all(p["props"]["principalId"] == PRINCIPAL for p in puts(env)), f"a group's principal was sent: {puts(env)}")
    expect(not signed_in_user_calls(env), "the user's object ID was looked up with a direct eligibility to use")


def signed_in_user_calls(env: Env) -> list[dict]:
    return [c for c in env.calls() if c["argv"][:3] == ["ad", "signed-in-user", "show"]]


def group_only_state() -> dict:
    """No direct eligibility: Contributor on the whole subscription through a group
    (the listing names the group as principal), and an Inherited one on rg-data-dev."""
    group = "77777777-7777-4777-8777-777777777777"
    elig = eligibilities()
    elig[sub_scope(SUB1)] = [
        eligibility("Contributor", sub_scope(SUB1), 21, member_type="Group", principal=group),
        eligibility("Contributor", rg(SUB1, "rg-data-dev"), 12, member_type="Inherited", principal=group),
    ]
    return {"eligibilities": elig, "active": {sub_scope(SUB1): []}}


def test_a_group_eligibility_is_activated_for_the_signed_in_user(tmp: Path) -> None:
    env = Env(tmp, **group_only_state())
    deep = env.git_repo(CONFIG)
    out = env.run("--dry-run", cwd=deep, script=PUP)
    ok(out)
    env.expect_read_only()
    for name in ("rg-app-dev", "rg-data-dev"):
        expect("would activate" in line_for(out, name), f"dry-run line: {line_for(out, name)}")
    expect("through a group" in out.stdout, f"no note that the eligibility comes through a group:\n{out.stdout}")
    env.log.write_text("")
    out = env.run(cwd=deep, script=PUP)
    ok(out)
    expect_activation_body(put_at(env, rg(SUB1, "rg-app-dev")), 21, "PT8H", "dev")  # the subscription's, on the RG
    expect_activation_body(put_at(env, rg(SUB1, "rg-data-dev")), 12, "PT4H", "dev")  # the RG's own, the narrowest
    expect(all(p["props"]["principalId"] == PRINCIPAL for p in puts(env)), f"a group's principal was sent: {puts(env)}")
    expect(len(signed_in_user_calls(env)) == 1, f"the object ID was not read exactly once: {signed_in_user_calls(env)}")
    # the activations are listed as active on the next run
    env.log.write_text("")
    out = env.run(cwd=deep, script=PUP)
    ok(out)
    expect(puts(env) == [], f"an active resource group was activated again: {puts(env)}")


def test_a_group_eligibility_fails_plainly_when_the_object_id_cannot_be_read(tmp: Path) -> None:
    env = Env(tmp, **group_only_state(), signed_in_user=None)
    for args in (("--dry-run",), ()):
        env.log.write_text("")
        out = env.run(*args, "--subscription", SUB1, "--rg", "rg-app-dev", "--rg", "rg-data-dev", script=PUP)
        ok(out, 1)
        for name in ("rg-app-dev", "rg-data-dev"):
            line = line_for(out, name)
            expect("failed" in line and "object ID" in line and "Insufficient privileges" in line, f"line: {line}")
        expect(puts(env) == [], f"a request was sent without the user's object ID: {puts(env)}")
        expect("2 failed" in out.stdout, f"summary:\n{out.stdout}")


def test_resource_group_in_another_subscription_is_named_and_not_sent(tmp: Path) -> None:
    here, there = rg(SUB1, "rg-moved"), rg(SUB2, "rg-moved")  # Contributor covers all of SUB1
    env = Env(subdir(tmp, "elsewhere"), **group_state(), missing_groups=[here])
    out = env.run("--subscription", SUB1, "--rg", "rg-moved", "--rg", "rg-app-dev", script=PUP)
    ok(out, 1)
    line = line_for(out, "rg-moved")
    expect("failed" in line and "no resource group rg-moved" in line and SUB2 in line and "Data Sub" in line,
           f"wrong-subscription line: {line}")
    expect([p["scope"] for p in puts(env)] == [rg(SUB1, "rg-app-dev")], f"PUTs: {puts(env)}")

    env = Env(subdir(tmp, "nowhere"), **group_state(), missing_groups=[here, there])
    out = env.run("--subscription", SUB1, "--rg", "rg-moved", script=PUP)
    ok(out, 1)
    line = line_for(out, "rg-moved")
    expect("no resource group rg-moved" in line and SUB2 not in line, f"missing-everywhere line: {line}")
    expect(puts(env) == [], f"PUTs: {puts(env)}")

    # no read access is not "missing": the request is still sent
    env = Env(subdir(tmp, "unreadable"), **group_state(), errors={"/resourceGroups/rg-moved?": {
        "http": "Forbidden", "code": "AuthorizationFailed", "message": "no read access"}})
    out = env.run("--subscription", SUB1, "--rg", "rg-moved", script=PUP)
    ok(out)
    expect(len(puts(env)) == 1, f"PUTs: {puts(env)}")


def test_deactivation_note_follows_the_request_wider_field(tmp: Path) -> None:
    pim = load_pim()
    outcome_type = pim.Outcome
    pim.az_rest = lambda *args, **kwargs: {"properties": {"status": "Revoked"}}
    request = pim.DownRequest(url=ARM + rg(SUB1, "a") + REQUESTS + "x", body={}, wider="")
    outcome = outcome_type("Contributor", "Dev Sub / a", "planned", "would deactivate", ["an unrelated note"],
                           request)
    pim.send_deactivation(outcome)
    expect(outcome.kind == "deactivated" and outcome.text == "deactivated",
           f"a note without a wider scope changed the result: {outcome.kind} {outcome.text!r}")
    wider = pim.DownRequest(url=request.url, body={}, wider="subscription Dev Sub")
    outcome = outcome_type("Contributor", "Dev Sub / a", "planned", "would deactivate", [], wider)
    pim.send_deactivation(outcome)
    expect(outcome.kind == "skipped" and "still active at subscription Dev Sub" in outcome.text,
           f"a wider scope was not reported: {outcome.kind} {outcome.text!r}")


def test_duration_under_a_minute_is_refused(tmp: Path) -> None:
    env = Env(tmp, active={})
    for value in ("PT30S", "PT0M", "PT59S"):
        for extra in ((), ("--dry-run",)):
            out = env.run("up", *extra, "--subscription", SUB1, "--rg", "rg-app-dev", "--duration", value)
            ok(out, 2)
            expect(value in out.stderr and "minute" in out.stderr, f"{value}: message:\n{out.stderr}")
    expect(env.calls() == [], f"a sub-minute duration called az: {env.calls()}")
    # seconds above a minute round down to whole minutes
    out = env.run("up", "--subscription", SUB1, "--rg", "rg-app-dev", "--duration", "PT1M30S")
    ok(out)
    expect_activation_body(put_at(env, rg(SUB1, "rg-app-dev")), 1, "PT1M", "dev")


def test_policy_max_under_a_minute_is_unknown(tmp: Path) -> None:
    for n, max_duration in enumerate(("PT0H", "PT30S", "PT0M")):
        pol = policies()
        pol[rg(SUB1, "rg-data-dev")] = [policy("Contributor", rg(SUB1, "rg-data-dev"), max_duration)]
        env = Env(subdir(tmp, str(n)), active={}, policies=pol)
        listed = env.run("list", "--subscription", SUB1)
        ok(listed)
        data = [line for line in listed.stdout.splitlines() if "rg-data-dev" in line]
        expect(data and "unknown" in data[0], f"{max_duration}: list shows {data}")
        for extra in (("--dry-run",), ()):
            env.log.write_text("")
            out = env.run("up", *extra, "--subscription", SUB1, "--rg", "rg-data-dev")
            ok(out, 1)
            line = line_for(out, "rg-data-dev")
            expect("failed" in line and "--duration" in line, f"{max_duration}: line: {line}")
            expect(puts(env) == [], f"{max_duration}: a request was sent: {puts(env)}")
    # seconds in a maximum round down, never to zero
    pol = policies()
    pol[rg(SUB1, "rg-data-dev")] = [policy("Contributor", rg(SUB1, "rg-data-dev"), "PT1H0M45S")]
    env = Env(subdir(tmp, "seconds"), active={}, policies=pol)
    ok(env.run("up", "--subscription", SUB1, "--rg", "rg-data-dev"))
    expect_activation_body(put_at(env, rg(SUB1, "rg-data-dev")), 2, "PT1H", "dev")


def test_malformed_arm_responses_are_skipped_not_a_crash(tmp: Path) -> None:
    listing = "/providers/Microsoft.Authorization/roleEligibilityScheduleInstances"
    good = eligibility("Contributor", rg(SUB1, "rg-app-dev"), 1)
    nested = eligibility("Contributor", rg(SUB1, "rg-nested"), 21)
    nested["properties"]["expandedProperties"] = {"roleDefinition": "oops", "scope": ["x"]}
    raw = {
        f"/subscriptions/{SUB2}{listing}": json.dumps({"value": None}),
        f"/subscriptions/{SUB1}{listing}": json.dumps({"value": [
            "a string", 5, {"properties": "not an object"}, {"properties": ["x"]}, nested, good],
            "nextLink": 5}),
        f"/subscriptions/{SUB1}/providers/Microsoft.Authorization/roleAssignmentScheduleInstances":
            json.dumps({"value": [{"properties": "oops"}, 7]}),
        "rg-app-dev/providers/Microsoft.Authorization/roleManagementPolicyAssignments":
            json.dumps({"value": [{"properties": ["x"]}, policy("Contributor", rg(SUB1, "rg-app-dev"), "PT8H")]}),
        "rg-nested/providers/Microsoft.Authorization/roleManagementPolicyAssignments":
            json.dumps({"value": [{"properties": {"roleDefinitionId": role_id(SUB1, "Contributor"),
                                                  "effectiveRules": 5}}]}),
    }
    env = Env(tmp, raw=raw)
    out = env.run("list")
    ok(out)
    expect("rg-app-dev" in out.stdout, f"the good item was dropped:\n{out.stdout}")
    ok(env.run("status"))
    out = env.run("up", "--subscription", SUB1, "--rg", "rg-app-dev", "--dry-run")
    ok(out)
    # a PUT that answers with a malformed body: a plain failure, not a crash
    env2 = Env(subdir(tmp, "put"), active={}, raw={f"rg-app-dev{REQUESTS}": json.dumps({"properties": "x"})})
    out = env2.run("up", "--subscription", SUB1, "--rg", "rg-app-dev")
    ok(out, 1)
    expect("failed" in line_for(out, "rg-app-dev"), out.stdout)
    env3 = Env(subdir(tmp, "down"), active=down_state(), raw={f"rg-app-dev{REQUESTS}": json.dumps({"properties": 3})})
    out = env3.run("down", "--subscription", SUB1, "--rg", "rg-app-dev")
    ok(out, 1)
    expect("failed" in line_for(out, "rg-app-dev"), out.stdout)


def test_non_json_from_az_rest_is_a_plain_error(tmp: Path) -> None:
    listing = f"/subscriptions/{SUB1}/providers/Microsoft.Authorization/roleAssignmentScheduleInstances"
    env = Env(tmp, raw={listing: "<html>proxy login</html>"})
    out = env.run("status", "--subscription", SUB1)
    ok(out, 1)
    expect("not JSON" in out.stderr and "active roles" in out.stderr, f"non-JSON message:\n{out.stderr}")


def test_up_with_little_time_left_says_how_to_get_a_fresh_activation(tmp: Path) -> None:
    near = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(minutes=9, seconds=40)
    active = {sub_scope(SUB1): [assignment("Contributor", rg(SUB1, "rg-app-dev"), 1, iso_z(near), linked=True),
                                assignment("Contributor", rg(SUB1, "rg-data-dev"), 2, iso_z(soon()), linked=True)]}
    env = Env(tmp, active=active)
    deep = env.git_repo(CONFIG)
    out = env.run(cwd=deep, script=PUP)
    ok(out)
    expect(puts(env) == [], f"a request was sent: {puts(env)}")
    after = out.stdout.split(line_for(out, "rg-app-dev"))[1].split("\n")[1]
    expect("ends in 9m" in after and "pim down" in after and "pup" in after, f"no refresh note:\n{out.stdout}")
    data_note = out.stdout.split(line_for(out, "rg-data-dev"))[1].split("\n")[1]
    expect("pim down" not in data_note, f"a refresh note on an activation with hours left:\n{out.stdout}")


def test_old_python_is_a_usage_error(tmp: Path) -> None:
    code = ("import sys; sys.version_info = (3, 10, 0, 'final', 0); sys.argv = ['pim']; "
            f"exec(compile(open({str(PIM)!r}).read(), 'pim', 'exec'), {{'__name__': '__main__'}})")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    expect(out.returncode == 2, f"expected exit 2, got {out.returncode}: {out.stderr}")
    expect("needs Python 3.11" in out.stderr, f"message: {out.stderr}")


def test_management_group_scope_is_recognised_in_any_case(tmp: Path) -> None:
    mg = "/providers/microsoft.management/managementgroups/mg-platform"
    item = eligibility("Reader", sub_scope(SUB1), 31)
    item["properties"]["scope"] = mg
    item["properties"]["expandedProperties"]["scope"] = {"id": mg, "displayName": "mg-platform"}
    elig = eligibilities()
    elig[sub_scope(SUB1)].append(item)
    env = Env(tmp, eligibilities=elig)
    out = env.run("list", "--subscription", SUB1)
    ok(out)
    expect(any(line.startswith("Reader") and "management group mg-platform" in line for line in out.stdout.splitlines()),
           f"lower-case managementgroups not recognised:\n{out.stdout}")


TESTS: list[Callable[[Path], None]] = [
    obj for name, obj in sorted(globals().items()) if name.startswith("test_") and callable(obj)
]


def main() -> int:
    # Optional arguments pick tests by a substring of their name.
    chosen = [t for t in TESTS if not sys.argv[1:] or any(a in t.__name__ for a in sys.argv[1:])]
    failed = 0
    for test in chosen:
        with tempfile.TemporaryDirectory() as tmp:
            try:
                test(Path(tmp).resolve())
                print(f"ok   {test.__name__}")
            except Exception as exc:  # noqa: BLE001 - report every failure, keep going
                failed += 1
                print(f"FAIL {test.__name__}: {exc}")
    print(f"\n{len(chosen) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
