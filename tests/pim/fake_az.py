#!/usr/bin/env python3
"""A fake `az` for the bin/pim tests.

It plays a small slice of Azure Resource Manager from the JSON file named by
FAKE_AZ_STATE, and appends every call to FAKE_AZ_LOG as one JSON object per line:
{"argv": [...]} plus, for `az rest`, "method", "url" and "body". It speaks only
the calls pim makes:

    az account list --output json
    az ad signed-in-user show --query id --output tsv
    az rest --method GET --url https://management.azure.com/subscriptions/{id}/
        resourceGroups/{name}?api-version=2021-04-01 --output json
    az rest --method GET --url https://management.azure.com/{scope}/providers/
        Microsoft.Authorization/{roleEligibilityScheduleInstances |
        roleAssignmentScheduleInstances | roleManagementPolicyAssignments}
        ?api-version=2020-10-01[&$filter=asTarget()] --output json
    az rest --method PUT --url https://management.azure.com/{scope}/providers/
        Microsoft.Authorization/roleAssignmentScheduleRequests/{guid}
        ?api-version=2020-10-01 --output json --body {...}

State keys:

    subscriptions   the list `az account list` prints
    signed_in_user  the object ID `az ad signed-in-user show` prints (default
                    SIGNED_IN_USER); null makes it fail the way it does when
                    Microsoft Graph refuses the read
    eligibilities   {scope: [instance, ...]}, returned for a listing at that scope
    active          {scope: [instance, ...]}, the same for assignment instances
    policies        {scope: [policy assignment, ...]}
    missing_groups  [resource group scope, ...]: a GET of one answers
                    ResourceGroupNotFound; any other resource group exists
    page_size       if set, listings come back in pages of this size, linked by
                    nextLink, the way ARM pages them
    not_logged_in   true makes every call fail the way a logged-out az does
                    (`az account list` warns and prints [], as the real one does)
    token_expired   true makes `az rest` fail with an AADSTS error while
                    `az account list` (read from az's local cache) still works
    errors          {url substring: {"http": "Forbidden", "code": ..., "message": ...}}
                    makes a matching `az rest` call fail with that ARM error
                    (PUT URLs included)
    put_status      the properties.status a PUT answers with: one string, or
                    {url substring: status} with "*" as the default
                    (default "Provisioned" for a SelfActivate and "Revoked"
                    for a SelfDeactivate, what a real tenant commonly answers)
    raw             {url substring: text} makes a matching `az rest` call print
                    that text as-is and exit 0, for malformed ARM answers
                    (checked before errors and PUT handling)

PUT {scope}/providers/Microsoft.Authorization/roleAssignmentScheduleRequests/{guid}
is checked the way ARM would, and a bad one fails with the ARM error
FakeAzBadRequest naming what is wrong: the request name a GUID, a JSON body
with properties.requestType SelfActivate or SelfDeactivate, a GUID principalId,
roleDefinitionId written at the request's subscription
(/subscriptions/<sub>/providers/Microsoft.Authorization/roleDefinitions/<guid>).
A SelfActivate also needs a non-empty justification, scheduleInfo with
startDateTime null and expiration {type AfterDuration, endDateTime null,
duration PT<h>H<m>M}, and linkedRoleEligibilityScheduleId the bare GUID of an
eligibility in the state for the same role and principal (for an eligibility
whose memberType is not Direct, the principal must be the signed-in user, as
Azure takes the group's members) whose scope is the request's scope or above it; one that links nothing fails with
RoleAssignmentRequestPolicyValidationFailed / EligibilityRule, as Azure does.
A Provisioned SelfActivate is added to the state's active list, so the next
run sees it. A SelfDeactivate needs only principalId and roleDefinitionId; when
it is accepted (status Revoked or Provisioned; PendingRevocation leaves it
active) the matching instance, the one at exactly
the request's scope for that role and principal, is removed from the state's
active list. One that matches nothing fails with RoleAssignmentDoesNotExist
(the real code is not documented; the fake picks one). Azure's refusal to end
an activation younger than five minutes is injected through `errors`, like any
other ARM error, with code ActiveDurationTooShort (also a guess).

Anything else it does not know (another method or path, a wrong api-version, a
listing without $filter=asTarget()) exits 1 with "fake az: unsupported", so a
test sees it.
"""

import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ARM = "https://management.azure.com"
API_VERSION = "2020-10-01"
# The signed-in user, the same as PRINCIPAL in run.py: the principal of a direct
# eligibility and the one an activation through a group names.
SIGNED_IN_USER = "99999999-9999-4999-8999-999999999999"
LISTING = re.compile(
    r"^(?P<scope>.*)/providers/Microsoft\.Authorization/"
    r"(?P<kind>roleEligibilityScheduleInstances|roleAssignmentScheduleInstances|roleManagementPolicyAssignments)$"
)
RESOURCE_GROUP = re.compile(r"^/subscriptions/[^/]+/resourceGroups/(?P<name>[^/]+)$", re.IGNORECASE)
REQUEST = re.compile(
    r"^(?P<scope>.*)/providers/Microsoft\.Authorization/roleAssignmentScheduleRequests/(?P<name>[^/]+)$"
)
GUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
DURATION = re.compile(r"^PT(?:(?P<h>\d+)H)?(?:(?P<m>\d+)M)?$")
STATE_KEY = {
    "roleEligibilityScheduleInstances": "eligibilities",
    "roleAssignmentScheduleInstances": "active",
    "roleManagementPolicyAssignments": "policies",
}


def option(args: list[str], *names: str) -> str | None:
    for name in names:
        if name in args:
            return args[args.index(name) + 1]
    return None


def unsupported(argv: list[str], why: str) -> int:
    print(f"fake az: unsupported call ({why}): {argv}", file=sys.stderr)
    return 1


def arm_error(http: str, code: str, message: str) -> int:
    payload = json.dumps({"error": {"code": code, "message": message}})
    print(f"ERROR: {http}({payload})", file=sys.stderr)
    return 1


def rest(argv: list[str], state: dict, method: str, url: str) -> int:
    if not url.startswith(ARM + "/"):
        return unsupported(argv, "not an ARM URL")
    for needle, text in state.get("raw", {}).items():
        if needle in url:
            print(text)
            return 0
    for needle, err in state.get("errors", {}).items():
        if needle in url:
            return arm_error(err.get("http", "Bad Request"), err["code"], err["message"])
    if method == "PUT":
        return put_request(argv, state, url)
    if method != "GET":
        return unsupported(argv, f"method {method}")

    parts = urlsplit(url)
    query = parse_qs(parts.query)
    group = RESOURCE_GROUP.match(parts.path)
    if group is not None:
        if query.get("api-version") != ["2021-04-01"]:
            return unsupported(argv, "resource group api-version")
        if parts.path.lower() in [m.lower() for m in state.get("missing_groups", [])]:
            return arm_error("Not Found", "ResourceGroupNotFound",
                             f"Resource group '{group['name']}' could not be found.")
        print(json.dumps({"id": parts.path, "name": group["name"]}))
        return 0
    match = LISTING.match(parts.path)
    if match is None:
        return unsupported(argv, "unknown path")
    if query.get("api-version") != [API_VERSION]:
        return arm_error("Bad Request", "InvalidApiVersionParameter",
                         f"The api-version '{query.get('api-version')}' is invalid.")
    kind = match["kind"]
    if kind != "roleManagementPolicyAssignments" and query.get("$filter") != ["asTarget()"]:
        return unsupported(argv, "listing without $filter=asTarget()")

    items = state.get(STATE_KEY[kind], {}).get(match["scope"], [])
    size = state.get("page_size")
    skip = int(query.get("$skiptoken", ["0"])[0])
    if not size:
        print(json.dumps({"value": items}))
        return 0
    page: dict = {"value": items[skip : skip + size]}
    if skip + size < len(items):
        base = url.split("&$skiptoken=")[0]
        page["nextLink"] = f"{base}&$skiptoken={skip + size}"
    print(json.dumps(page))
    return 0


def covers(above: str, scope: str) -> bool:
    above, scope = above.lower().rstrip("/"), scope.lower().rstrip("/")
    return scope == above or scope.startswith(above + "/")


def put_request(argv: list[str], state: dict, url: str) -> int:
    """A roleAssignmentScheduleRequests PUT, checked and answered as ARM would."""
    parts = urlsplit(url)
    match = REQUEST.match(parts.path)
    if match is None:
        return unsupported(argv, "PUT to an unknown path")
    if parse_qs(parts.query).get("api-version") != [API_VERSION]:
        return arm_error("Bad Request", "InvalidApiVersionParameter", "The api-version is invalid.")
    scope, name = match["scope"], match["name"]

    def bad(why: str) -> int:
        return arm_error("Bad Request", "FakeAzBadRequest", why)

    if not GUID.match(name):
        return bad(f"the request name {name!r} is not a GUID")
    raw = option(argv, "--body", "-b")
    try:
        body = json.loads(raw) if raw else None
    except json.JSONDecodeError:
        return bad("the body is not JSON")
    props = body.get("properties") if isinstance(body, dict) else None
    if not isinstance(props, dict):
        return bad("the body has no properties object")
    kind = props.get("requestType")
    if kind not in ("SelfActivate", "SelfDeactivate"):
        return bad(f"requestType is {kind!r}")
    principal = props.get("principalId")
    if not isinstance(principal, str) or not GUID.match(principal):
        return bad(f"principalId is {principal!r}, not a GUID")
    sub = scope.split("/")[2] if scope.lower().startswith("/subscriptions/") else None
    role_def = props.get("roleDefinitionId") or ""
    role_match = re.fullmatch(r"/subscriptions/([^/]+)/providers/Microsoft\.Authorization/roleDefinitions/([^/]+)",
                              str(role_def))
    if role_match is None or role_match[1].lower() != (sub or "").lower() or not GUID.match(role_match[2]):
        return bad(f"roleDefinitionId {role_def!r} is not a role definition at subscription {sub}")
    role_guid = role_match[2].lower()

    eligibility = None
    duration = None
    if kind == "SelfActivate":
        justification = props.get("justification")
        if not isinstance(justification, str) or not justification.strip():
            return bad("justification is missing")
        schedule = props.get("scheduleInfo")
        expiration = schedule.get("expiration") if isinstance(schedule, dict) else None
        if not isinstance(expiration, dict) or "startDateTime" not in schedule or schedule["startDateTime"] is not None:
            return bad(f"scheduleInfo must have startDateTime null and an expiration: {schedule!r}")
        if expiration.get("type") != "AfterDuration" or expiration.get("endDateTime", "x") is not None:
            return bad(f"expiration must be AfterDuration with endDateTime null: {expiration!r}")
        duration = DURATION.match(str(expiration.get("duration") or ""))
        if duration is None or not (duration["h"] or duration["m"]):
            return bad(f"duration {expiration.get('duration')!r} is not an ISO 8601 duration like PT8H")
        linked = props.get("linkedRoleEligibilityScheduleId")
        if not isinstance(linked, str) or not GUID.match(linked):
            return bad(f"linkedRoleEligibilityScheduleId {linked!r} is not a bare GUID")
        for items in state.get("eligibilities", {}).values():
            for item in items:
                p = item["properties"]
                if (p["roleEligibilityScheduleId"].rsplit("/", 1)[-1].lower() == linked.lower()
                        and p["roleDefinitionId"].rsplit("/", 1)[-1].lower() == role_guid
                        and covers(p["scope"], scope)
                        and (p["principalId"] == principal
                             if p.get("memberType", "Direct") == "Direct"
                             else principal == state.get("signed_in_user", SIGNED_IN_USER))):
                    eligibility = item
        if eligibility is None:
            return arm_error("Bad Request", "RoleAssignmentRequestPolicyValidationFailed",
                             'The following policy rules failed: ["EligibilityRule"]')

    gone: list[dict] = []
    if kind == "SelfDeactivate":
        for items in state.get("active", {}).values():
            gone += [i for i in items
                     if i["properties"]["scope"].lower() == scope.lower()
                     and i["properties"]["roleDefinitionId"].rsplit("/", 1)[-1].lower() == role_guid
                     and i["properties"]["principalId"] == principal
                     and i["properties"].get("linkedRoleEligibilityScheduleId")]
        if not gone:
            return arm_error("Bad Request", "RoleAssignmentDoesNotExist",
                             "There is no active assignment of this role at this scope to end.")

    default = "Provisioned" if kind == "SelfActivate" else "Revoked"
    status = state.get("put_status", default)
    if isinstance(status, dict):
        status = next((v for k, v in status.items() if k != "*" and k in url), status.get("*", default))
    now = datetime.now(timezone.utc).replace(microsecond=0)
    answer = {**props, "scope": scope, "status": status, "createdOn": now.isoformat().replace("+00:00", "Z")}
    if kind == "SelfActivate":
        answer["scheduleInfo"] = {**props["scheduleInfo"], "startDateTime": answer["createdOn"]}
    print(json.dumps({
        "id": f"{scope}/providers/Microsoft.Authorization/roleAssignmentScheduleRequests/{name}",
        "name": name, "type": "Microsoft.Authorization/RoleAssignmentScheduleRequests",
        "properties": answer,
    }))

    if kind == "SelfDeactivate" and status in ("Revoked", "Provisioned"):
        for items in state.get("active", {}).values():
            items[:] = [i for i in items if i not in gone]
        Path(os.environ["FAKE_AZ_STATE"]).write_text(json.dumps(state))
    if kind == "SelfActivate" and status == "Provisioned" and sub and eligibility is not None:
        end = now + timedelta(hours=int(duration["h"] or 0), minutes=int(duration["m"] or 0))
        elig = eligibility["properties"]
        rg_name = scope.rsplit("/", 1)[-1]
        instance = {
            "id": f"{scope}/providers/Microsoft.Authorization/roleAssignmentScheduleInstances/{name}",
            "name": name,
            "properties": {
                "scope": scope, "roleDefinitionId": role_def, "principalId": principal,
                "linkedRoleEligibilityScheduleId": elig["roleEligibilityScheduleId"],
                "assignmentType": "Activated", "memberType": elig.get("memberType", "Direct"),
                "status": "Provisioned",
                "startDateTime": answer["createdOn"], "endDateTime": end.isoformat().replace("+00:00", "Z"),
                "expandedProperties": {
                    "roleDefinition": elig["expandedProperties"]["roleDefinition"],
                    "scope": {"id": scope, "displayName": rg_name,
                              "type": "resourcegroup" if "/resourceGroups/" in scope else "subscription"},
                },
            },
        }
        state.setdefault("active", {}).setdefault(f"/subscriptions/{sub}", []).append(instance)
        Path(os.environ["FAKE_AZ_STATE"]).write_text(json.dumps(state))
    return 0


def main(argv: list[str]) -> int:
    state = json.loads(Path(os.environ["FAKE_AZ_STATE"]).read_text())
    entry: dict = {"argv": argv}
    if argv[:1] == ["rest"]:
        entry["method"] = (option(argv, "--method", "-m") or "GET").upper()
        entry["url"] = option(argv, "--url", "--uri", "-u")
        entry["body"] = option(argv, "--body", "-b")
    with open(os.environ["FAKE_AZ_LOG"], "a") as log:
        log.write(json.dumps(entry) + "\n")

    if argv[:2] == ["account", "list"]:
        if state.get("not_logged_in"):
            print('WARNING: Please run "az login" to access your accounts.', file=sys.stderr)
            print("[]")
            return 0
        print(json.dumps(state.get("subscriptions", [])))
        return 0

    if argv[:3] == ["ad", "signed-in-user", "show"]:
        if state.get("not_logged_in"):
            print("ERROR: Please run 'az login' to setup account.", file=sys.stderr)
            return 1
        user = state.get("signed_in_user", SIGNED_IN_USER)
        if user is None:
            print("ERROR: Insufficient privileges to complete the operation.", file=sys.stderr)
            return 1
        print(user)
        return 0

    if argv[:1] == ["rest"]:
        if state.get("not_logged_in"):
            print("ERROR: Please run 'az login' to setup account.", file=sys.stderr)
            return 1
        if state.get("token_expired"):
            print("ERROR: AADSTS70043: The refresh token has expired or is invalid due to sign-in "
                  "frequency checks by conditional access. To re-authenticate, please run:\n"
                  "az login --scope https://management.core.windows.net//.default", file=sys.stderr)
            return 1
        if entry["url"] is None:
            return unsupported(argv, "no --url")
        return rest(argv, state, entry["method"], entry["url"])

    return unsupported(argv, "unknown command")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
