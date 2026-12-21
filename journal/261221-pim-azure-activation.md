# pim and pup: Azure PIM activation from a Codespace

New helper `bin/pim` (and `bin/pup`, which is `pim up`): activates the user's eligible Azure
resource roles, Contributor by default, on the resource groups a work repo names in
`.azure-pim.toml`, for the policy maximum, justification "dev". Subcommands `list`, `status`,
`up`, `down`; `pim` alone prints help. Installed on PATH by `scripts/11-dotfiles.sh`; tested by
`tests/pim/run.py` (66 tests, a fake `az`), which CI runs. Guide: `docs/pim.md`.

## Decisions

- **ARM REST through `az rest`, api-version 2020-10-01.** There is no `az` PIM command. `az rest`
  reuses the login, the cloud and the proxy CA bundle, so the script never handles a token.
- **Single-file stdlib Python with a `uv run --script` shebang.** The logic is JSON, ISO-8601
  durations and TOML; Python's stdlib reads TOML (`tomllib`, 3.11+), YAML would need PyYAML.
  `base:ubuntu-24.04` has no `python3` at all (checked with Docker); the shebang fetches one when
  needed. Tests follow the repo's stdlib fake-CLI pattern, not pytest: CI must not need PyPI.
  The shebang adds `--no-config --python >=3.11` (from a post-commit security review): pim runs
  inside other people's repos, and uv would otherwise honour their `uv.toml`/`[tool.uv]` (package
  index, Python download mirror) or `.python-version`. On uv 0.13.16 the repo's `uv.toml` was not
  read in a test even without the flag; the flags make it independent of uv's version.
- **Config committed in the work repo** (the user's call, to see if teammates want it).
- **`pim` is the tool, `pup` the shortcut**: one file, dispatched on argv[0]; `install` copies the
  symlink's target, so `pup` on PATH is a real file.
- **Activate at the resource group even when eligible at the subscription.** Microsoft documents
  narrowing the scope for the portal; the REST call is assumed to allow it too (to be confirmed live).
- **Per-subscription listings**, because a tenant-wide `asTarget()` call is undocumented.
- **"Active" = linked to an eligibility and has an end time**; `assignmentType` is not trusted
  (the only doc sample contradicts its obvious reading).
- **Higher roles** (Owner, User Access Administrator, RBAC Administrator) are reported after `up`
  and activated only with `--role` on the command line; a higher role in the config is refused.
- **`down` ends only resource-group activations**; a subscription-wide one is left for the portal.

## Found along the way

- The Codespace's Azure CLI is pinned at 2.68.0, before `az login --claims-challenge` (2.76.0).
  Filed as #140; decided after the live check shows whether MFA is a problem. Confirmed (release notes).
- The `/done` code review caught three real defects before merge, each fixed with a test seen red:
  - `--rg ..` built `.../resourceGroups/../providers/...`, which the HTTP client collapses to a
    subscription-scope request. Confirmed by dry run. Names are now validated and every PUT's scope
    is checked.
  - `role = "Owner"` in the config made plain `pup` activate Owner. Now a config error.
  - `down` counted only `Provisioned` as success; a deactivation is reported as `Revoked`.
    Suspected from Microsoft examples, not observed: on the live-check list.

## Not yet verified

Everything ran against a fake `az` only. Unknown until the live check in a Codespace (plan unit
W5): the resource-group-scope PUT against a subscription eligibility; the status a real tenant
returns for activation (`Provisioned` vs `Granted`) and deactivation (`Revoked`); whether an
eligible-only user can read `roleManagementPolicyAssignments`; whether a `SelfDeactivate` needs
the eligibility link; the real code of the under-five-minutes refusal; MFA on az 2.68.0.

## What is deliberately not done

- Entra directory roles and PIM for Groups: other APIs; the user's eligibility is direct.
- The Mac: Codespaces only for now.
- Approval and ticket workflows: not used in this tenant; a ticket-requiring policy fails clearly.
- `pim init` to write the config from `pim list`.
- Raising the Azure CLI pin (#140).
- A broad refactor of the duplicated up/down loops: only small shared helpers were extracted.
