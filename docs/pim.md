# pim and pup: Azure PIM activation

**Status:** active. **Last updated:** 2026-12-29. **Last verified:** 2026-12-29 (`pup` run against the real tenant: four roles held through groups activated in two subscriptions, shown by `pim status`; `python3 tests/pim/run.py` passes; `pim down` not yet run against the real tenant).

> Purpose
>
> How to activate your eligible Azure roles (Contributor by default) from a
> Codespace with `pim` and its short form `pup`: the config file, every command
> and flag, the rules it follows, and what to do when it fails.

## 1. Setup

- Codespaces only. `scripts/11-dotfiles.sh` installs `pim` and `pup` on `PATH`
  (`/usr/local/bin`, or `~/.local/bin` without sudo), each as its own
  executable. In the repo `bin/pup` is a symlink to `bin/pim`; on `PATH` `pup` is
  a copy that dispatches on its own name.
- `az` comes from `scripts/18-azure-cli.sh`. Run `az login` first: `pim` reuses
  that login and never handles a token.
- `pim` is one stdlib Python file (3.11 or newer, for `tomllib`). Its `uv`
  shebang runs it on the system Python when that is new enough and fetches one
  otherwise, so nothing else needs installing.
- The shebang runs `uv` with `--no-config` and `--python >=3.11`, so a work
  repo's `uv.toml`, `[tool.uv]` settings or `.python-version` can't change which
  Python runs `pim` or where `uv` downloads from.
- Put `.azure-pim.toml` in the work repo (section 2), then run `pup`.

## 2. Config: `.azure-pim.toml`

- Lives at the git root of the repo you run `pim` from (the folder
  `git rev-parse --show-toplevel` prints). Commit it in the work repo.
- Flags override it. Outside a git repo only flags count.

```toml
role = "Contributor"        # optional; default Contributor; never a higher role
justification = "dev"       # optional; default "dev"

[[scope]]                   # one block per subscription
subscription = "1111aaaa-2222-3333-4444-555555555555"   # subscription ID
resource_groups = ["rg-app-dev", "rg-data-dev"]          # required, not empty
```

- `subscription` takes the ID (a GUID), not the name.
- `resource_groups` is required, and not empty, in every `[[scope]]`. Each
  name must follow Azure's rule: 1 to 90 letters, digits, underscores, hyphens,
  periods or parentheses, not ending in a period. The same rule applies to
  `--rg` (exit 2, nothing sent, even with `--dry-run`), so `..` or `a/b` can
  never move a request to the whole subscription.
- `role` can't be Owner, User Access Administrator or Role Based Access
  Control Administrator: those are activated only when you pass `--role` on the
  command line, so a config naming one is a config error (exit 2).
- Only `role`, `justification` and `[[scope]]` (double brackets) are allowed at
  the top, and only `subscription` and `resource_groups` inside a scope.
  `role` and `justification` must be non-empty text.
- Invalid TOML or any rule above: `pim` prints `Couldn't use <path>: it has N
  problem(s)` with each one, exits 2 and sends nothing.
- `up` and `down` act only on resource groups named here or by `--rg`; they
  never guess a scope. With none named, `up` prints what is eligible and exits 2.

How flags combine with the config:

- `--subscription ID --rg NAME`: exactly those resource groups.
- `--subscription ID` alone: the config's resource groups in that subscription;
  if it names none, exit 2.
- `--rg NAME` alone: only when the config names exactly one subscription;
  otherwise exit 2 with `--rg needs --subscription here`.

## 3. Commands

```
pim                  help (same as pim --help)
pim -h | --help      every command and flag, with examples
pim list             what you are eligible for
pim status           what is active now
pim up   [flags]     activate
pim down [flags]     deactivate early
pup      [flags]     exactly pim up
```

### 3.1 `pim list`

- Lists eligible roles by scope, with the longest activation each role's policy
  allows, in every enabled subscription `az` can see.
- Flags roles above Contributor (Owner, User Access Administrator, Role Based
  Access Control Administrator) and marks scopes named in `.azure-pim.toml`.
- Flag: `--subscription ID` limits it to one subscription.

### 3.2 `pim status`

- Lists active PIM activations: role, scope, end time (with its zone name) and
  time left. Permanent assignments are not shown.
- Reads the config's subscriptions, else every enabled one.
- Flag: `--subscription ID`.

### 3.3 `pim up` and `pup`

`pup` is `pim up`: one file, dispatched on the command name.

| Flag | Meaning | Default |
|------|---------|---------|
| `--role NAME` | role to activate | config `role`, else `Contributor` |
| `--subscription ID` | subscription | the config's |
| `--rg NAME` | resource group; repeat for more | the config's |
| `--dry-run` | print the requests, send nothing | off |
| `-j`, `--justification TEXT` | reason recorded with the activation | config `justification`, else `dev` |
| `--duration DURATION` | length: `4h`, `90m`, `1h30m` or `PT4H` | the policy maximum; never longer |

Examples:

```bash
pup                       # Contributor on the config's resource groups, policy maximum
pup --dry-run             # show the requests, send nothing
pup -j "fix deploy" --duration 2h
pup --role Owner --subscription 1111aaaa-2222-3333-4444-555555555555 --rg rg-app-dev
```

### 3.4 `pim down`

- Ends your activations of the role early on the config's resource groups, or
  the ones the flags name. Only activations at the resource group itself.
- An activation at the subscription is reported and left alone (exit 1):
  ending it would remove the role from every resource group under it. End it in
  the portal.
- Azure refuses to end an activation less than five minutes old; `down` says
  so and the other resource groups carry on.
- Azure answers a deactivation `Revoked` (or `Provisioned`): both count as
  ended. `PendingRevocation` is reported as "not ended yet" (exit 1); check
  with `pim status` a minute later.
- Nothing active: "nothing to deactivate", exit 0.
- Flags: `--role NAME`, `--subscription ID`, `--rg NAME` (repeatable) and
  `--dry-run` (prints the requests, sends nothing), with the same defaults as
  `up`.

## 4. Behaviour

- **Already active:** skipped, with the time left. Never an error. With
  under 15 minutes left, `up` adds a line saying when it ends and to run
  `pim down` then `pup` for a fresh activation (Azure refuses a second
  activation while one is active); still exit 0.
- **Duration:** the policy maximum unless `--duration` asks for less. The
  maximum comes from the role's policy at the resource group, or at the
  eligibility's scope when the resource group lists none. A `--duration` over
  it exits 2 naming both, before anything is sent. When the maximum can't be
  read, that resource group fails and asks for `--duration`; with `--duration`
  it is sent unchecked and Azure enforces the limit. Durations are whole
  minutes: a `--duration` under one minute exits 2, seconds in a policy
  maximum are rounded down, and a maximum under one minute counts as unknown.
- **Group eligibilities:** a direct eligibility (`memberType` `Direct`) is
  used when there is one. Otherwise one that comes through a group (`Group`,
  `Inherited`) is activated for you, the way the portal does it: the request
  names your own object ID as `principalId` (read once with
  `az ad signed-in-user show`, since the listing names the group) and links the
  group's eligibility schedule. The output notes it. If the object ID can't be
  read, for example under a service principal login, that resource group
  fails and nothing is sent for it.
- **Wrong subscription:** when the eligibility sits above the resource group,
  `up` first asks Azure whether that subscription has the resource group. If it
  doesn't, that one fails, naming the subscription that does.
- **Activations show up late:** Azure can take a few minutes to list a new
  activation, so `pim status` straight after `up` may not show it yet.
- **Eligible higher up:** an eligibility at the subscription (or above) that
  covers a requested resource group is activated at the resource group, the
  narrower scope. The output names the scope the eligibility sits on.
- **Higher roles:** after `up`, one notice lists any Owner, User Access
  Administrator or Role Based Access Control Administrator you are eligible for
  on the same scopes. `pim` activates them only when `--role` names them on
  the command line; the config's `role` can't name them.
- **Policy rules:** read before sending. A justification is always sent. A
  policy that requires a ticket fails that resource group (tickets are not
  supported; activate it in the portal). A refusal from Azure prints one plain
  line, not raw JSON. A
  request waiting for approval is reported as "waiting for approval", never as
  done.
- **Two passes:** `up` reads and checks every resource group first, then sends.
  A usage error stops it before any request; one resource group failing does
  not stop the others.
- **Times:** end times show the zone name and the time left. A Codespace runs
  on UTC.
- **Exit codes:** `0` every requested scope is active (for `down`: inactive);
  `1` at least one scope failed, has no eligibility or waits for approval (for
  `down`: failed, or the role is active at the subscription);
  `2` usage or config error, and nothing was sent.

## 5. Troubleshooting

| Symptom | Cause and fix |
|---------|---------------|
| "the Azure CLI is not logged in, or its login has expired" | Run `az login` and try again. |
| "failed: … MFA" | The policy needs MFA and the `az` token doesn't carry it. Run `az logout && az login`, sign in with MFA, then `pup` again. The pinned `az` 2.68.0 has no `--claims-challenge`; see [issue #140](https://github.com/johnmathews/codespaces-setup/issues/140). |
| "the Azure CLI (az) is not installed or not on PATH" | `scripts/18-azure-cli.sh` has not run. Run `bash setup.sh --only 18-azure-cli.sh` in the codespaces-setup checkout (`setup-status` shows why it failed), then `az login`. |
| "Couldn't use … .azure-pim.toml: it has N problem(s)" | Each problem is listed with its key; fix the file (section 2). Nothing was sent. |
| "… is not a resource group name Azure allows" | A name in `--rg` or `resource_groups` breaks Azure's naming rule (section 2), for example `..`, a `/` or a final period. Fix the name. Nothing was sent. |
| `role = "Owner"` "grants more than Contributor" | The config names a higher role. Remove the `role` line and pass `--role Owner` when you mean it. |
| "--duration … is shorter than a minute" | Azure takes activations in whole minutes. Pass at least `1m`. |
| "Couldn't read your own object ID (az ad signed-in-user show)" | The eligibility comes through a group, and the request has to name you. `az` couldn't read your user from Microsoft Graph: run `az login` as yourself (a service principal has no signed-in user), or activate it in the portal (PIM, My roles). |
| "there is no resource group … in …" | `.azure-pim.toml` (or `--subscription`) names it under the wrong subscription. The line says which one has it: give each subscription its own `[[scope]]` block. |
| `pim status` doesn't show a role `up` just activated | Azure lists a new activation after a few minutes. Run `pim status` again shortly. |
| "It ends in Nm. For a fresh activation, run pim down …" | The activation has under 15 minutes left. Run the `pim down` it prints, then `pup` again. |
| `down`: "not ended yet: Azure is still ending it" | Azure answered `PendingRevocation`. Run `pim status` in a minute. |
| "--rg needs --subscription here" | The config names more than one subscription, or none. Add `--subscription ID`. |
| `pim` prints a Python version message | The system `python3` is older than 3.11. Run the installed `pim` (the `uv` shebang fetches a newer Python), not `python3 bin/pim`. |
| `pup` finds no scope (exit 2) | No resource groups named by `.azure-pim.toml` or `--rg` (including `--subscription` alone for a subscription the config doesn't list). It prints what you are eligible for; add the file, or pass `--subscription` and `--rg`. |
| `down`: "activated less than five minutes ago" | Azure refuses to end an activation in its first five minutes. Run `pim down` again shortly. |
| `down`: "it is active at subscription" | The activation covers the whole subscription (a management group behaves the same); `pim down` never ends that. End it in the portal (PIM, Active assignments). |
| "requested, waiting for approval" | The role's policy needs an approver. The request is in; it is not active until someone approves it. |
| Role missing from `pim list` | You are not eligible, or eligible on a scope in another subscription. Run `pim list` without `--subscription`. |

## 6. How it talks to Azure

- Every call is `az rest` against the ARM REST API (api-version `2020-10-01`),
  so it reuses `az login`, the cloud and the proxy CA bundle. There is no `az`
  command for PIM.
- Reads, per subscription: `roleEligibilityScheduleInstances` and
  `roleAssignmentScheduleInstances` (filter `asTarget()`), and
  `roleManagementPolicyAssignments` for the maximum duration and the rules.
- Writes: a `roleAssignmentScheduleRequests` PUT at the resource group scope,
  `SelfActivate` for `up`, `SelfDeactivate` for `down`.
- One Microsoft Graph read, only for an eligibility through a group:
  `az ad signed-in-user show --query id` for the `principalId`.
- Entra directory roles and PIM for Groups are out of scope: they use another
  API.

## 7. Tests

- `python3 tests/pim/run.py` runs the real `bin/pim` against a fake `az` on
  `PATH`. It needs no network or Azure login, and CI runs it (the `pim
  (end-to-end, fake az)` step).
- `shellcheck` and `shfmt` skip `bin/pim`: it is Python.
