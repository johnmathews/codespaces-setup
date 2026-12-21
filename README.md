# codespaces-setup

Scripts to set up a new GitHub Codespace with a full, opinionated development environment.

## Table of contents

- [Choosing a base image (read this first)](#choosing-a-base-image-read-this-first)
- [Manual steps (do these yourself)](#manual-steps-do-these-yourself)
- [Updating an existing Codespace](#updating-an-existing-codespace)
- [Logs](#logs)
- [Troubleshooting: my Codespace came up half-built](#troubleshooting-my-codespace-came-up-half-built)
- [Getting started](#getting-started)
  - [As account-wide dotfiles (any repo)](#as-account-wide-dotfiles-any-repo)
  - [As this repo's devcontainer (this repo only)](#as-this-repos-devcontainer-this-repo-only)
  - [Manual](#manual)
- [What it installs](#what-it-installs)
- [Structure](#structure)
- [Customisation](#customisation)
- [Development](#development)
- [GitHub CLI authentication](#github-cli-authentication)
- [Neovim configuration](#neovim-configuration)
- [Related repositories](#related-repositories)

## Choosing a base image (read this first)

**If your Codespace comes up missing Neovim, yazi or stylua, your base image is too old.** This is the
single most common cause of a partial setup, and it is a one-line fix.

A repo's base image is set by its own `.devcontainer/devcontainer.json`. There is **no account-wide
setting** — a repo with no devcontainer gets GitHub's default "universal" image.
Account-wide dotfiles cannot change that image. Neovim now requires **glibc 2.39+**
(Ubuntu 24.04+ or Debian 13+), as enforced by its upstream bootstrap.

| Image | Base OS | glibc | Works with this kit? |
| --- | --- | --- | --- |
| `universal:2` | Ubuntu 20.04 (focal) | 2.31 | **No** — Neovim, yazi and stylua cannot run; `zoxide` is not packaged |
| `universal:6` | Ubuntu 24.04 (noble) | 2.39 | Yes |
| `python:1-3.12-bookworm` | Debian bookworm | 2.36 | No — too old for Neovim |
| `base:ubuntu-24.04` | Ubuntu 24.04 (noble) | 2.39 | Yes — what this repo pins |

`universal:2` is the *focal* line and is four major versions behind; everything from `universal:3`
onward is noble. If you have `universal:2` pinned, that is almost certainly a leftover rather than a
decision.

**Which to pick**

- **`universal:6`** — the everything-image: Python, Node, Java, .NET, Go, Ruby, conda, all preinstalled.
  Choose it when you don't want to think about what a repo needs, or when moving off `universal:2` with
  the least risk. It is large (~10 GB+), so Codespaces take noticeably longer to create.
- **`base:ubuntu-24.04`** — a focused image. Add Python or other project tooling as
  `features` rather than choosing an older Debian bookworm image.

Changing the image requires creating a **new** Codespace — rebuilding an existing one will not switch it.

**Example: a Python project**

```json
{
  "name": "my-python-project",
  "image": "mcr.microsoft.com/devcontainers/base:ubuntu-24.04",

  // Anything the image does not already provide.
  "features": {
    "ghcr.io/devcontainers/features/python:1": {},
    "ghcr.io/devcontainers/features/node:1": {},
    "ghcr.io/devcontainers/features/github-cli:1": {}
  },

  // Runs once, when the Codespace is created. Codespaces secrets are already
  // present as environment variables here.
  "postCreateCommand": "bash .devcontainer/setup.sh",

  "customizations": {
    "vscode": {
      "extensions": ["ms-python.python", "charliermarsh.ruff"]
    }
  }
}
```

Swap the `image` line for `mcr.microsoft.com/devcontainers/universal:6` if you would rather have
everything preinstalled and drop the `features` block.

**On an older image anyway?** The Neovim bootstrap fails with a clear platform message;
the runner records the failure and continues installing independent tools. Other unsupported
steps may be reported as *skipped* — see
[Troubleshooting](#troubleshooting-my-codespace-came-up-half-built).

If you need to run the script manually:

```bash
git clone https://github.com/johnmathews/codespaces-setup.git ~/codespaces-setup
cd ~/codespaces-setup
bash setup.sh
exec zsh
```

The script is idempotent – safe to run multiple times.

## Manual steps (do these yourself)

`setup.sh` automates everything it can, but two things **cannot** be scripted and must be done by hand in **every**
Codespace (any repo, not just this one). Do these and the environment is complete.

### 1. Set the terminal font (UI step, browser Codespaces)

The container installs **MesloLGS NF** (the Nerd Font that gives Powerlevel10k its icons/glyphs), but a **browser-based**
Codespace renders the VS Code terminal on _your local machine_, so the in-container font does nothing there. You must
install the font locally and point VS Code at it:

1. **Install the font on your local machine** — download all four MesloLGS NF variants and install them:
   <https://github.com/romkatv/powerlevel10k#meslo-nerd-font-patched-for-powerlevel10k>
2. **Tell VS Code to use it** — open the Settings UI (`Cmd/Ctrl+,`), search for **`terminal.integrated.fontFamily`**, and
   set it to:

   ```
   "MesloLGS NF"
   ```

   (Or add `"terminal.integrated.fontFamily": "MesloLGS NF"` to `settings.json`.)

This is a per-machine VS Code setting, so you only do it **once per local machine**, not once per Codespace. Without it,
the prompt shows tofu boxes (□) instead of icons. The in-container install (`scripts/14-fonts.sh`) is only used when you
access the Codespace over **SSH**. See also [Neovim configuration](#neovim-configuration).

### 2. Authenticate the GitHub CLI (once per Codespace)

Codespaces auto-injects a `GITHUB_TOKEN` that is **scoped to the repo the Codespace was created from**, and `gh`/git
prefer it — so you can't push to _other_ repos until you log in as yourself. `configs/.zshrc` already runs
`unset GITHUB_TOKEN GH_TOKEN` for interactive shells; you just need to authenticate **once per Codespace**:

```bash
gh auth login          # GitHub.com → HTTPS → paste a PAT or use the web flow
```

After that, `git push`/`pull` work against any repo (via the `gh` credential helper wired up in
`configs/.gitconfig_managed`). Full details and the "give me the restricted token back" escape hatch are in
[GitHub CLI authentication](#github-cli-authentication).

## Updating an existing Codespace

**There is no `update.sh`, deliberately.** `setup.sh` _is_ the update path: every step is idempotent, so
re-running it brings an existing Codespace up to date with this repo. What was previously missing is the
step everyone forgets — **the checkout itself is stale**. Under the dotfiles route your Codespace holds the
copy GitHub cloned at creation time, so re-running it faithfully re-applies the version you started with.

`setup.sh` now fetches and fast-forwards its own checkout before doing anything else, then re-execs once so
the run uses the new code:

```bash
bash <repo>/setup.sh                 # pull, then run everything
```

If the checkout has uncommitted changes it is **never** reset — you are warned and the run continues on
your code. A missing `origin`, a non-git directory, or an unreachable network are all warned about and
survived: an update is an improvement to the run, never a precondition for it. `SETUP_NO_SELF_UPDATE=1`
turns it off (the devcontainer path sets this, because that checkout is already current).

> **One-time bootstrap.** A Codespace created *before* this landed is running a `setup.sh` that has no
> self-update block, so it cannot pull itself the first time — by definition, the fix has to already be on
> disk to run. Pull by hand once, after which `bash setup.sh` keeps itself current:
>
> ```bash
> git -C /workspaces/.codespaces/.persistedshare/dotfiles pull
> ```

### Updating just one thing

The two things that change most often are the Claude assets and the Neovim config, and both have a group:

```bash
bash <repo>/setup.sh --group claude   # configs/claude/ → ~/.claude (skills + commands)
bash <repo>/setup.sh --group nvim     # Neovim config, pinned tools, and the plugin sync
bash <repo>/setup.sh --group shell    # .zshrc, aliases, gitconfig, Oh My Zsh/p10k
bash <repo>/setup.sh --only 09-uv.sh  # one named step
bash <repo>/setup.sh --list           # what can be selected
```

Or the wrapper, which does the same thing with less typing from anywhere on the system:

```bash
codespaces-update claude
```

A few things worth knowing:

- **Groups are names for subsets of the existing `STEPS` array, not a second list of commands.** That is the
  whole design: a parallel update list would silently stop including new steps, which is exactly the defect
  `ci/lint-steps.sh` exists to prevent. A CI check asserts every group member is a real entry in `STEPS`.
- **A selection runs in `STEPS` order**, not the order you typed, because `STEPS` is the only thing that
  knows what must run before what.
- **Unknown arguments are an error**, not a silent full run.
- **The `nvim` group runs the plugin sync in the foreground**, so you can watch it and see any failure. The
  unattended full run still launches it in the background.
- **A clean partial run does not clear the "setup failed" signal.** That signal answers "is this environment
  fully set up?", which only a full run can answer — otherwise a one-group update would mask a machine that
  is still broken. `setup-status` says so explicitly, and a clean full run still clears it.

## Logs

**Start here: `setup-status`.** It is installed on `PATH` and answers "what happened during setup?" without
you needing to know any file paths:

```bash
setup-status              # what failed, what is missing, and how to fix it
setup-status --verbose    # every step, including the ones that passed
setup-status --json       # the raw run record, for scripting
```

It exits non-zero if the last run did not complete, so it is usable in a script.

`setup.sh` mirrors all of its output to a per-run log **next to the script**, in `<repo>/.setup-logs/`,
with `latest.log` always pointing at the most recent run. (It falls back to `~/.cache/` when the checkout
is not writable.) This works even when setup runs in the background — e.g. as the Codespaces
`postCreateCommand`, which is the path where nobody is watching the terminal:

```bash
tail -f "$(setup-status --log)"          # the last run's log, wherever it landed
tail -f <repo>/.setup-logs/latest.log    # same thing, if you are in the repo
```

Alongside it, each run writes `summary-<run-id>.json` (and `latest.json`): a machine-readable record of
every step with its status, duration, and how many attempts it needed. That is what `setup-status` reads.

The Neovim plugin pre-load runs in the background and logs separately:

```bash
nvim-log                  # alias for: tail -f ~/.cache/nvim-setup.log
```

## Troubleshooting: my Codespace came up half-built

**This is expected on a flaky or slow network, and it is fixable in one command.** Setup installs ~17
tools, nearly all of them downloaded. A step that cannot reach its download does not stop the rest of the
run — it is recorded, the run continues, and the failure is reported at the end.

1. **Ask what happened.**

   ```bash
   setup-status
   ```

   It names each failed step, each tool that is missing even though its step reported success, anything
   skipped because a dependency failed, and anything that needed retries (a sign the network was flaky
   rather than the tool being broken).

2. **You will also be told at shell start.** If a run did not finish cleanly, every new interactive shell
   prints a notice until a later run completes cleanly. It works in both zsh and bash.

3. **Re-run. This is the fix, and it is safe.**

   ```bash
   bash <repo>/setup.sh
   ```

   This pulls the latest version of this repo into the checkout first (see
   [Updating an existing Codespace](#updating-an-existing-codespace)) — worth knowing, because if the step
   failed for a reason that has since been fixed upstream, re-running the old copy would reproduce the
   failure forever. Every step is idempotent *and* verifies its own work: a guard checks that the installed
   binary actually runs and is the pinned version, so a half-finished install from an interrupted run is
   detected and repaired rather than skipped. Re-running also automatically re-attempts anything that failed.

4. **Or re-run just the one step**, if you know which:

   ```bash
   bash <repo>/setup.sh --only 09-uv.sh
   bash <repo>/scripts/09-uv.sh          # same step, without the runner
   ```

   `setup-status` prints the exact command for each failed step. Note that a *partial* run deliberately
   leaves the failure signal in place even when it succeeds — only a full run can declare the environment
   healthy.

5. **On a genuinely slow link**, give the retries more room:

   ```bash
   RETRY_ATTEMPTS=8 RETRY_BASE_DELAY=10 bash <repo>/setup.sh
   ```

   Other knobs: `RETRY_TIMEOUT` (per-attempt wall clock, default 180s), `SETUP_STEP_TIMEOUT` (per-step,
   default 1200s), `SETUP_RETRY_PASS=0` (disable the end-of-run retry pass).

6. **If Neovim opens without its plugins**, that pre-load runs in the background and finishes after setup
   does. `setup-status` reports its state; to re-run it:

   ```bash
   nvim --headless '+Lazy! sync' +qa
   ```

## Getting started

There are two independent ways this runs in Codespaces. They do **not** depend on each other, and the dotfiles route is
the one that works across _every_ repo.

| Mechanism                              | Scope                         | Runs when                                                                                            |
| -------------------------------------- | ----------------------------- | ---------------------------------------------------------------------------------------------------- |
| **Dotfiles** (account setting)         | Every Codespace, **any** repo | On each Codespace you create, regardless of repository                                               |
| **`devcontainer.json`** (in this repo) | **This repo only**            | Only when you open a Codespace on `codespaces-setup` (or a repo whose `.devcontainer` symlinks here) |

### As account-wide dotfiles (any repo)

Set `johnmathews/codespaces-setup` as your dotfiles repository under **GitHub → Settings → Codespaces → "Automatically
install dotfiles"**. GitHub then clones it into every new Codespace and runs the first install script it recognises, in
this order:

```
install.sh → install → bootstrap.sh → bootstrap → script/bootstrap → setup.sh → setup → script/setup
```

`setup.sh` is on that list, so it runs automatically. It derives its own location (so it works from wherever GitHub
clones the dotfiles repo) and is fully self-contained (installs everything via apt/curl — it does **not** rely on this
repo's `devcontainer.json` features or image).

**Where the scripts live:** GitHub clones your dotfiles repo into every new Codespace at
`/workspaces/.codespaces/.persistedshare/dotfiles`, then runs `setup.sh` from there. So this repo's contents (including
`scripts/` and `configs/`) end up under that path — for example `/workspaces/.codespaces/.persistedshare/dotfiles/setup.sh`.
The tools it installs are placed elsewhere on the system (binaries under `/opt/<tool>-<version>` symlinked into
`/usr/local/bin`, and dotfiles copied into `$HOME`); the path above is just where the checkout of _this_ repo lands.

Notes:

- Only **one** dotfiles repo can be designated per account.
- The target repo's own `devcontainer.json` is **not** replaced — dotfiles run _on top of_ whatever base image/features
  that repo defines. `setup.sh` assumes a Debian/Ubuntu (`apt`) base, which covers the default image and most
  devcontainers, but not non-Debian images.
- If the dotfiles install fails, the Codespace still starts; check the creation log (Command Palette → "Codespaces: View
  Creation Log") or `~/.cache/codespaces-setup.log`.

### As this repo's devcontainer (this repo only)

Opening a Codespace on this repository (or a repo whose `.devcontainer` symlinks here) runs the `postCreateCommand` in
`.devcontainer/devcontainer.json`, which calls `.devcontainer/post-create.sh` → `setup.sh`. This applies **only** to this
repo, not to others. (If you also have dotfiles enabled, `setup.sh` runs twice here. That is safe for *installation* — every
step is idempotent — but the two runs interleave into one log and race on the failure signal, so prefer
`setup-status`, which reads a per-run record rather than the shared log.)

### Manual

```bash
git clone https://github.com/johnmathews/codespaces-setup.git ~/codespaces-setup
cd ~/codespaces-setup
bash setup.sh
exec zsh
```

The script is idempotent – safe to run multiple times.

## What it installs

| Tool                        | Version  | Purpose                                                                                                                     |
| --------------------------- | -------- | --------------------------------------------------------------------------------------------------------------------------- |
| **Neovim**                  | Upstream pin (currently v0.12.6) | Editor and bootstrap from [johnmathews/neovim](https://github.com/johnmathews/neovim) |
| **Node.js**                 | 22 LTS   | Required for Neovim Mason LSP servers / formatters                                                                          |
| **eza**                     | v0.20.14 | Modern `ls` replacement                                                                                                     |
| **yazi**                    | v0.4.2   | Terminal file manager                                                                                                       |
| **lazygit**                 | v0.60.0  | Git TUI                                                                                                                     |
| **atuin**                   | latest   | Shell history (local, no sync in Codespaces)                                                                                |
| **uv**                      | latest   | Python package manager                                                                                                      |
| **Claude Code**             | latest   | AI coding assistant CLI                                                                                                     |
| **Claude skills/commands**  | —        | Personal `/engineering-team`, `/design-system`, `/sitrep` and `issues` skills + `/done`, `/merge-push`, `/prompt` and `/sync-claude` slash commands (and the script `/sync-claude` runs), deployed into `~/.claude` |
| **GitHub CLI** (`gh`)       | v2.95.0  | GitHub from the terminal; also used as git's credential helper                                                              |
| **Azure CLI** (`az`)        | v2.68.0  | Azure from the terminal; installed via `uv` (isolated env; works behind the TLS-intercepting proxy)                         |
| **`pim` / `pup`**           | —        | Activate your eligible Azure PIM roles (Contributor by default) for the resource groups a repo's `.azure-pim.toml` names; `pim list`, `status`, `up`, `down`. Installed on `PATH` by `11-dotfiles.sh`; see [docs/pim.md](docs/pim.md) |
| **Zsh** + **Oh My Zsh**     | —        | Shell                                                                                                                       |
| **Powerlevel10k** (lean)    | —        | Zsh theme                                                                                                                   |
| **zsh-autosuggestions**     | —        | Fish-style suggestions                                                                                                      |
| **zsh-syntax-highlighting** | —        | Command highlighting                                                                                                        |
| **Git identity**            | —        | Sets global `user.name` and `user.email` for commits                                                                        |
| **Editor tooling**          | —        | Formatters/linters on `PATH` (`prettierd`, `biome`, `eslint_d`, `markdownlint`, `ruff`, `mypy`, `stylua`, `shfmt`) + `glow` |

### CLI tools installed via apt

`htop`, `ffmpeg`, `7zip`, `jq`, `poppler-utils`, `fd-find`, `ripgrep`, `fzf`, `zoxide`, `imagemagick`, `tree`, `bat`,
`tmux`, `rsync`, `sqlite3`

## Structure

```
.devcontainer/
  devcontainer.json     # Codespace auto-setup (postCreateCommand: bash setup.sh)
configs/
  .zshrc                # Zsh configuration
  .zsh_aliases          # Shell aliases
  .gitconfig_managed    # Git aliases + portable settings (included from ~/.gitconfig)
  claude/               # Personal Claude Code assets, deployed into ~/.claude
    skills/engineering-team/   # /engineering-team skill (SKILL.md + phases/ + references/)
    skills/sitrep/             # /sitrep skill: a fixed-shape status update in any session (shape lives in engineering-team's references/status-updates.md)
    skills/issues/             # issues skill: filing and updating GitHub/Linear issues (references/issues.md, scripts/issue_labels.py); engineering-team, /done and /prompt point here
    skills/design-system/      # /design-system skill: brand → claude.ai design system → app code (Vue worked; other frameworks mapped), Tailwind or plain CSS (SKILL.md + references/ + scripts/ + templates/)
    commands/done.md           # /done slash command
    commands/merge-push.md     # /merge-push slash command
    commands/prompt.md         # /prompt slash command
    commands/sync-claude.md    # /sync-claude: keeps ~/.claude and this tree equal (pulls before it pushes)
    scripts/sync-claude.sh     # the script /sync-claude runs, deployed to ~/.claude/scripts/
    hooks/block-fable.py       # PreToolUse hook that refuses Fable; deployed to ~/.claude/hooks/ and registered in settings.json by setup and by /sync-claude
scripts/
  01-apt-packages.sh    # Install CLI tools via apt
  02-nodejs.sh          # Install Node.js 22 (official tarball into /usr/local)
  03-neovim.sh          # Run upstream bootstrap after config checkout + general tools
  04-neovim-config.sh   # Clone johnmathews/neovim → ~/.config/nvim
  05-eza.sh             # Install eza binary
  06-yazi.sh            # Install yazi binary
  07-lazygit.sh         # Install lazygit binary
  08-atuin.sh           # Install atuin (local history only)
  09-uv.sh              # Install uv Python package manager
  10-zsh-setup.sh       # Install Oh My Zsh, plugins, Powerlevel10k
  11-dotfiles.sh        # Deploy .zshrc, aliases, gitconfig; set default shell to zsh
  12-claude-code.sh     # Install Claude Code CLI
  13-nvim-plugins.sh    # Upstream pinned plugin/Mason/parser sync (background)
  14-fonts.sh           # Install MesloLGS NF Nerd Font (in-container; SSH use)
  lib.sh                # SOURCED by the steps, never run as one: the shared retry /
                        # net_curl / install-guard helpers. Deliberately absent
                        # from STEPS and listed EXEMPT in ci/lint-steps.sh.
  15-dev-tools.sh       # Install formatters/linters + glow that Neovim needs on PATH
  16-gh.sh              # Install GitHub CLI (gh) from release tarball
  17-claude-skills.sh   # Deploy configs/claude/ skills + commands into ~/.claude
  19-claude-config-dir.sh  # Keep ~/.claude on /workspaces so sessions survive a rebuild
  18-azure-cli.sh       # Install Azure CLI (az) via uv, symlinked into /usr/local/bin
bin/
  setup-status          # Report what the last setup run did; deployed onto PATH
  codespaces-update     # Thin wrapper, deployed onto PATH by 11-dotfiles.sh:
                        # `codespaces-update claude` → setup.sh --group claude.
                        # Forwards a group name and NOTHING else — it must never
                        # learn which scripts exist, or it becomes a second STEPS list.
  pim                   # Azure PIM role activation (stdlib Python); `pup` is a symlink to it.
                        # Deployed onto PATH by 11-dotfiles.sh; see docs/pim.md
ci/
  lint-steps.sh         # Assert every scripts/NN-*.sh is wired into setup.sh's STEPS,
                        # and that every --group member is a real entry in STEPS
  lint-conventions.sh   # Assert the per-script conventions (strict mode, log(), retry)
  lint-skill-versions.sh  # Assert each design-system script declares SCRIPT_VERSION and
                        # bumps it when changed (projects' copies compare against it)
.github/workflows/
  ci.yml                # shellcheck + shfmt + lint-steps + skill gates on push/PR
docs/
  development.md        # CI checks, local lint commands, how to add a step
  issue-labels.md       # Filing and updating issues (GitHub or Linear): label scheme, TL;DR-first body, applying it to a repo
  pim.md                # pim and pup: Azure PIM activation, config, commands, troubleshooting
tests/
  setup-resilience/             # The runner's behaviour: failure accounting, timeouts,
                                # interrupts, the retry pass (headless, in CI)
  claude-config-dir/            # ~/.claude -> /workspaces/.claude-config merge + links (headless, in CI)
  engineering-team-probes/      # Manual, LLM-in-the-loop regression probes for the skill router
  engineering-team-triggering/  # Does the skill's description: fire on the right prompts? (LLM measure on-demand; parsers CI-checked)
  engineering-team-drift/       # Rule-ownership drift-scan: index can't lie about a rule's home; worktree cmds keep --path-format=absolute (headless, in CI)
  engineering-team-command-links/ # Link-check: the commands' and skills' cross-references into engineering-team and other vendored skills (~/.claude/skills/<name>/...) still resolve (headless, in CI)
  issue-labels/                 # issue_labels.py against a fake gh: apply, check, verify, check-body and check-comment (headless, in CI)
  pim/                          # bin/pim and pup against a fake az on PATH (headless, in CI)
  design-system-triggering/     # Does the design-system skill's description: fire on the right prompts? (LLM measure on-demand; parsers CI-checked)
journal/                # Dated development-journal entries
setup.sh                # Main entry point AND the update path – self-updates its own
                        # checkout, then runs the ordered STEPS array (or a subset of
                        # it via --only/--group), then launches 13-nvim-plugins.sh in
                        # the background on full runs
deploy-engineering-team-skill.sh  # Standalone: overwrite ~/.claude engineering-team
                        # skill with this repo's copy (only the skill; see below)
```

> **Note:** `setup.sh` runs an explicit, ordered `STEPS` array — **not** every file in `scripts/`. Filename number
> prefixes are labels, not run order, and `13-nvim-plugins.sh` is absent from `STEPS` (launched in the background on a
> full run; appended as a foreground step by `--group nvim`). Adding a script means also adding it to `STEPS`;
> `ci/lint-steps.sh` enforces this, and also that every `--group` names only real `STEPS` entries. See
> [docs/development.md](docs/development.md).

## Customisation

Edit the file in this repo, then re-apply it. On an existing Codespace, **pull first** — `bash setup.sh`
does that for you, and `--only`/`--group` narrow it to the step you changed (see
[Updating an existing Codespace](#updating-an-existing-codespace)). Running `bash scripts/NN-….sh`
directly still works and is the fastest loop when you are editing the repo in place.

- **Shell config**: edit `configs/.zshrc` then re-run `bash setup.sh --group shell`
- **Aliases**: edit `configs/.zsh_aliases` then re-run `bash setup.sh --group shell`
- **Git aliases**: edit `configs/.gitconfig_managed` then re-run `bash setup.sh --group shell`
- **Git identity**: `scripts/11-dotfiles.sh` sets global Git user details for the Codespace
- **Claude skills/commands**: edit them in `~/.claude` on the main machine, then run `/sync-claude` there. It
  pulls any change made here into `~/.claude` first, then pushes its own, runs the skill checks, and merges a PR
  into `main` (CLAUDE.md has the three-way rule). It ends by registering every hook under `configs/claude/hooks/`
  in `~/.claude/settings.json`, so a pulled hook works with no extra step. A Codespace picks them up with `bash setup.sh --group claude`. To add another skill or command, drop it into
  `configs/claude/skills/<name>/` or `configs/claude/commands/<name>.md` and wire it into the deploy calls in
  `scripts/17-claude-skills.sh`. For the common case of just re-pushing the `engineering-team` skill after an
  edit, run `bash deploy-engineering-team-skill.sh` — it deploys *only* that skill and overwrites the local
  copy unconditionally (no commands, no diff-skip). Changing a `design-system` script means bumping its
  `SCRIPT_VERSION` ([docs/development.md](docs/development.md#changing-a-design-system-script))
- **Neovim**: the config lives in [johnmathews/neovim](https://github.com/johnmathews/neovim); pull it and
  re-sync the plugins with `bash setup.sh --group nvim` (the plugin sync runs in the foreground here, so you
  see it finish or fail)
- **Editor tooling**: `scripts/15-dev-tools.sh` installs the formatters/linters (and `glow`) that Neovim expects on
  `PATH`. `.zshrc` also points Node/Python at the system CA bundle so Mason can install npm/pip tools behind a
  TLS-intercepting proxy (otherwise installs fail with `SELF_SIGNED_CERT_IN_CHAIN`)
- **Local overrides** (not managed here): `~/.zshrc.local` and `~/.zsh_aliases.local`
- **Prompt**: run `p10k configure` after setup to customise the Powerlevel10k theme

## Development

The "product" is the provisioning scripts. The **runner** (`setup.sh`) and the **shared helpers**
(`scripts/lib.sh`) are covered by a real behavioural test suite; the **installers themselves are not
executed by CI at all**, so a defect in one is latent until a Codespace is created. Naming that second
half is what makes it actionable — see [docs/development.md](docs/development.md).

CI (`.github/workflows/ci.yml`) runs on every push to `main` and PR. The setup-path checks, runnable
locally:

```bash
# shell correctness and formatting
shellcheck setup.sh deploy-engineering-team-skill.sh scripts/*.sh ci/*.sh \
  bin/setup-status bin/codespaces-update .devcontainer/post-create.sh \
  tests/setup-resilience/run.sh tests/claude-config-dir/run.sh \
  configs/claude/scripts/sync-claude.sh tests/sync-claude/run.sh
shfmt -i 2 -ci -kp -d setup.sh deploy-engineering-team-skill.sh scripts ci bin .devcontainer configs/claude/scripts tests/sync-claude

# structural gates
bash ci/lint-steps.sh                    # every scripts/NN-*.sh is wired into STEPS,
                                         # and every --group member is a real STEPS entry
bash ci/lint-conventions.sh              # per-script conventions (strict mode, log(), retry)
bash ci/lint-conventions.sh --selftest   # ...and each of those rules can still go red
zsh -n configs/.zshrc configs/.zsh_aliases
python3 -c "import json; json.load(open('.devcontainer/devcontainer.json'))"

# behaviour
bash tests/setup-resilience/run.sh       # the runner: failure accounting, timeouts,
                                         # interrupts, the retry pass, the verdict,
                                         # --only/--group selection, the self-update
python3 tests/pim/run.py                 # bin/pim and pup against a fake az (no Azure login)
```

`docs/development.md` lists the skill-related checks too; this block is the setup path only.

## GitHub CLI authentication

Codespaces auto-injects a `GITHUB_TOKEN` environment variable that is **scoped to the repository the Codespace was
created from**. `gh` (and git) prefer that token over any stored credentials, so `gh auth login` refuses to save your own
token while it is set, and you can't push to _other_ repos.

To work around this, `configs/.zshrc` runs `unset GITHUB_TOKEN GH_TOKEN` for interactive shells. Once it's cleared,
authenticate as yourself **once per Codespace**:

```bash
gh auth login          # choose GitHub.com → HTTPS → paste a PAT or use the web flow
```

After that, `git push`/`pull` work against any repo because `configs/.gitconfig_managed` registers
`gh auth git-credential` as git's credential helper for `github.com`.

If you specifically need the original restricted token back in a shell (e.g. for headless automation), re-export it:
`export GITHUB_TOKEN=...`.

## Neovim configuration

The Neovim config is pulled directly from [johnmathews/neovim](https://github.com/johnmathews/neovim) into
`~/.config/nvim`. The managed checkout is updated before `scripts/03-neovim.sh`
invokes its `scripts/bootstrap-linux`. Upstream `scripts/versions.env` owns Neovim,
tree-sitter CLI, StyLua and uv pins and download digests. Bootstrap also installs
pynvim, required apt packages (passwordless sudo), and Node if missing or below 20.
`SKIP_APT=1` skips upstream apt provisioning only; install its prerequisites yourself.

General Node/uv/editor tooling runs first; upstream bootstrap runs afterward.
`~/.local/bin` comes first on PATH in setup, standalone steps, Bash and Zsh, so
upstream tools take precedence over older `/usr/local/bin` installations.
After bootstrap, `/usr/local/bin/nvim` points to the user-local binary and the
obsolete `/opt/nvim-v0.11.5` installation is removed. Step 01 preinstalls
`lua-check` alongside the other bootstrap prerequisites, avoiding an unnecessary
upstream apt refresh when a third-party apt source is broken.
Both unattended and interactive installs retain system CA trust for proxy environments.

`scripts/13-nvim-plugins.sh` invokes upstream `scripts/sync-plugins` **in the
background** with bounded retries. It restores locked plugin commits, installs
Mason tools and parsers, removes stale parsers, and verifies `lazy-lock.json` is
unchanged; it never runs `Lazy sync` or independent parser updates here.
The first sync can take several minutes: wait for `setup-status` to report `ok`
before opening Neovim. Progress is in `~/.cache/nvim-setup.log`; status is in
`~/.cache/nvim-setup.status`. Failures (including missing prerequisites) record
`incomplete` and exit nonzero. To pull the latest config and re-sync, run
`bash setup.sh --group nvim` — that group runs the sync **in the foreground** so an
interactive update shows you the failure instead of hiding it in a log; `bash
scripts/13-nvim-plugins.sh` runs the sync alone.
Each attempt first restores the managed checkout's committed `lazy-lock.json`;
upstream refusals (exit 2) are not retried. New Zsh shells show a notice while
sync is running. Bootstrap defaults to three 300-second attempts to fit the
runner's 1200-second step budget; increasing `NVIM_BOOTSTRAP_TIMEOUT` requires
increasing `SETUP_STEP_TIMEOUT` to cover all attempts and backoff.
There is no need for another `install.sh`: GitHub already recognizes `setup.sh`.

## Related repositories

- [johnmathews/neovim](https://github.com/johnmathews/neovim) – Neovim configuration
- [johnmathews/home-server](https://github.com/johnmathews/home-server) – Ansible roles (particularly the
  `shell_environment` role that this repo mirrors for Codespaces)
