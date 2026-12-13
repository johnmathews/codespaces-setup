#!/usr/bin/env bash
# Behavioural test for configs/claude/scripts/sync-claude.sh, the /sync-claude script.
#
# Runs the script as a machine would: installed in a throwaway ~/.claude, against a
# bare clone of this repo standing in for GitHub (its path holds the repo slug, so
# the script's origin check passes). B is this repo's HEAD; a second commit on the
# bare "origin" plays a change merged from elsewhere. No PR can be opened against a
# bare clone, so the push case stops at that step on purpose. Needs git, gh signed
# in (or GH_TOKEN), python3, node, and uv for wordmark.py's selftest. Asserts:
#
#   1. No recorded base: decides only what history settles, stops (exit 2).
#   2. With a base: one plan pushes a local edit and a local deletion, pulls a
#      repo-only file, and merges a file both sides changed in different places.
#   3. Both sides changed the same place: stops (exit 2), changes nothing, saves
#      the merge attempt with conflict markers.
#   4. Only the repo changed: pulls into ~/.claude with backups, moves the base,
#      creates no worktree, fast-forwards the checkout.
#   5. In sync, using the recorded base: nothing to do, and the checkout still
#      fast-forwards to origin/main (a dirty one is left alone).
#   6. Push path: merges into ~/.claude, passes the checks, pushes its branch,
#      then stops at the PR (exit 1).
#   7. The repo holds a newer sync-claude.sh: the running copy pulls it and
#      restarts on it.
#   8. The CI gate, with a fake gh past the PR: it merges when the ci workflow
#      passed even though another check (the smoke test) failed, and names that
#      check; it merges nothing when the ci workflow failed.
#   9. A gh merge that exits non-zero after the PR merged is a merge.
#  10. Hooks: a real sync registers every hooks/* asset in settings.json, once,
#      keeping the file's other settings; a dry run registers nothing; a
#      settings.json that will not parse is a note, not a failed sync.
#  11. The rename from sync-skills: a base recorded under the old ref is used
#      and moved to the new one (not in a dry run), and the old command and
#      script are removed from ~/.claude, with a copy kept.

set -uo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "${WORK}"' EXIT
export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=test@example.com
export GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=test@example.com
if [[ -z "${GH_TOKEN:-}" ]]; then GH_TOKEN="$(gh auth token)" && export GH_TOKEN; fi

fail=0
check() {
  local desc="$1"
  shift
  if "$@"; then
    echo "  ok   ${desc}"
  else
    echo "  FAIL ${desc}"
    sed 's/^/       /' "${WORK}/out"
    fail=1
  fi
}

ORIGIN="${WORK}/johnmathews/codespaces-setup.git"
# The origin's main is one commit holding the tree of this checkout's HEAD, the
# commit under test. Seeded from `git archive` rather than cloned or pushed: a clone
# takes the repository's HEAD, which in a worktree or CI's detached checkout is
# another commit, and a push is refused from a shallow checkout (CI's skill-versions
# step fetches with --depth=1). No case needs the repo's history.
# -b main on both: CI's git defaults to master, and a bare repo whose HEAD names a
# missing branch clones empty.
git init -q --bare -b main "${ORIGIN}"
mkdir -p "${WORK}/seed"
git -C "${REPO_DIR}" archive HEAD | tar -x -C "${WORK}/seed"
git -C "${WORK}/seed" init -q -b main
git -C "${WORK}/seed" add -A
git -C "${WORK}/seed" commit -q -m "the commit under test"
git -C "${WORK}/seed" push -q "${ORIGIN}" main
git clone -q "${ORIGIN}" "${WORK}/repo"
B="$(git -C "${WORK}/repo" rev-parse origin/main)"
DS=configs/claude/skills/design-system

# A change merged "from elsewhere" after B: the end of SKILL.md, and a new file.
git clone -q "${ORIGIN}" "${WORK}/other"
echo "Repo-side line at the end." >>"${WORK}/other/${DS}/SKILL.md"
echo "# Added in the repo" >"${WORK}/other/${DS}/references/new-in-repo.md"
git -C "${WORK}/other" add -A
git -C "${WORK}/other" commit -q -m "repo-side change"
git -C "${WORK}/other" push -q origin HEAD:main

# ~/.claude as installed from B, with no recorded base.
fresh_home() {
  rm -rf "${WORK:?}/home" "${WORK:?}/state"
  mkdir -p "${WORK}/home"
  git -C "${WORK}/repo" archive "${B}" configs/claude | tar -x -C "${WORK}/home"
  mv "${WORK}/home/configs/claude" "${WORK}/home/.claude"
  rm -rf "${WORK}/home/configs"
  git -C "${WORK}/repo" update-ref -d refs/sync-claude/base 2>/dev/null || true
  git -C "${WORK}/repo" update-ref -d refs/sync-skills/base 2>/dev/null || true
}
skill() { echo "${WORK}/home/.claude/skills/design-system/SKILL.md"; }
edit_top() {
  python3 - "$(skill)" <<'EOF'
import pathlib, sys
p = pathlib.Path(sys.argv[1])
p.write_text(p.read_text().replace("# Design system\n", "# Design system\n\nLocal line near the top.\n", 1))
EOF
}
local_edits() {
  edit_top
  echo "local edit" >>"${WORK}/home/.claude/skills/engineering-team/references/writing-style.md"
  rm "${WORK}/home/.claude/skills/design-system/templates/brand-doc.md"
}
run() {
  HOME="${WORK}/home" XDG_STATE_HOME="${WORK}/state" CODESPACES_SETUP_DIR="${WORK}/repo" \
    "${WORK}/home/.claude/scripts/sync-claude.sh" "$@" >"${WORK}/out" 2>&1
  echo $? >"${WORK}/rc"
}
rc_is() { [[ "$(cat "${WORK}/rc")" == "$1" ]]; }
out_has() { grep -qE "$1" "${WORK}/out"; }
head_is_origin() { [[ "$(git -C "${WORK}/repo" rev-parse HEAD)" == "$(git -C "${WORK}/repo" rev-parse origin/main)" ]]; }
base_is_origin() { [[ "$(git -C "${WORK}/repo" rev-parse refs/sync-claude/base)" == "$(git -C "${WORK}/repo" rev-parse origin/main)" ]]; }

echo "1. no recorded base"
fresh_home
local_edits
run --dry-run
check "stops with exit 2" rc_is 2
check "SKILL.md, changed on both sides, is a conflict" out_has "conflict ${DS}/SKILL.md"
check "the deleted template is pulled back, not pushed as a deletion" out_has "pull ${DS}/templates/brand-doc.md"
check "a dry run registers no hook" test ! -e "${WORK}/home/.claude/settings.json"

echo "2. three-way plan against base B"
run --dry-run --base "${B}"
check "exit 0" rc_is 0
check "a local-only edit is pushed" out_has "^  push .*writing-style.md"
check "a local deletion is pushed" out_has "^  push .*brand-doc.md"
check "a repo-only file is pulled" out_has "^  pull .*new-in-repo.md"
check "a file both changed in different places is merged" out_has "^  merge .*SKILL.md"

echo "3. overlapping change"
fresh_home
edit_top
echo "Local line at the end." >>"$(skill)"
cp "$(skill)" "${WORK}/before"
run --base "${B}"
check "stops with exit 2" rc_is 2
check "reports the conflict" out_has "^  conflict .*SKILL.md"
check "leaves ~/.claude unchanged" cmp -s "${WORK}/before" "$(skill)"
check "saves the attempt with conflict markers" grep -rq "^<<<<<<< this machine" "${WORK}/state/sync-claude/conflicts"

echo "4. only the repo changed"
fresh_home
run --base "${B}"
check "exit 0" rc_is 0
check "the repo's edit is pulled" grep -q "Repo-side line at the end." "$(skill)"
check "the repo's new file is pulled" test -f "${WORK}/home/.claude/skills/design-system/references/new-in-repo.md"
check "the old copy is backed up" bash -c "ls '${WORK}'/state/sync-claude/backups/*/skills/design-system/SKILL.md >/dev/null"
check "the base moves to origin/main" base_is_origin
check "no worktree was made" test "$(git -C "${WORK}/repo" worktree list | wc -l)" -eq 1
check "the checkout fast-forwards to origin/main" head_is_origin

echo "5. in sync"
git -C "${WORK}/repo" reset -q --hard "${B}"
run
check "exit 0, nothing to do" bash -c "grep -q 'already in sync' '${WORK}/out'"
check "the checkout still fast-forwards to origin/main" head_is_origin
git -C "${WORK}/repo" reset -q --hard "${B}"
touch "${WORK}/repo/uncommitted"
run
check "a checkout with local changes is left alone" test "$(git -C "${WORK}/repo" rev-parse HEAD)" == "${B}"
check "and says so" out_has "not on a clean main"
rm "${WORK}/repo/uncommitted"

echo "6. push path"
fresh_home
local_edits
run --base "${B}"
check "the repo's change is merged into ~/.claude" grep -q "Repo-side line at the end." "$(skill)"
check "the local change survives the merge" grep -q "Local line near the top." "$(skill)"
check "every skill check ran" out_has "check: python3 tests/issue-labels"
check "the branch reached origin" bash -c "git -C '${ORIGIN}' branch --list 'sync-claude-*' | grep -q sync"
check "stops at the PR with exit 1" rc_is 1

echo "7. a newer sync-claude.sh in the repo"
git -C "${WORK}/other" pull -q
python3 - "${WORK}/other/configs/claude/scripts/sync-claude.sh" <<'EOF'
import pathlib, sys
p = pathlib.Path(sys.argv[1])
p.write_text(p.read_text().replace("set -euo pipefail\n", "set -euo pipefail\n# newer copy\n", 1))
EOF
git -C "${WORK}/other" commit -q -am "newer sync script"
git -C "${WORK}/other" push -q origin HEAD:main
fresh_home
run --base "${B}"
check "exit 0" rc_is 0
check "the newer script is pulled" grep -q "^# newer copy" "${WORK}/home/.claude/scripts/sync-claude.sh"
check "it stays executable" test -x "${WORK}/home/.claude/scripts/sync-claude.sh"
check "the run restarts on it" out_has "restarting on it"
check "the restarted run finishes in sync" out_has "already in sync"

echo "8. the CI gate is the ci workflow alone"
# A fake gh: signed in, opens a PR, finds one ci.yml run whose conclusion the
# case chooses, and reports a failed smoke check beside a passing lint.
mkdir -p "${WORK}/fakebin"
cat >"${WORK}/fakebin/gh" <<'EOF'
#!/usr/bin/env bash
echo "gh $*" >>"${FAKE_GH_LOG}"
case "$1 $2" in
  "auth status") exit 0 ;;
  "pr create") echo "https://github.com/johnmathews/codespaces-setup/pull/999" ;;
  "run list") [[ " $* " == *" --workflow ci.yml "* ]] && echo 4242 ;;
  "run watch") exit 0 ;;
  "run view") echo "${FAKE_CI_CONCLUSION}" ;;
  "pr checks")
    printf 'lint\tpass\t1m\thttps://example.invalid/1\n'
    printf 'smoke (universal:6)\tfail\t5m\thttps://example.invalid/2\n'
    exit 1
    ;;
  "pr merge")
    # FAKE_MERGE_RC: gh's exit after merging; a real gh exits 1 when its
    # local branch cleanup fails, though the merge has landed.
    [[ " $* " == *" --delete-branch "* ]] && echo "fake gh: --delete-branch" >>"${FAKE_GH_LOG}"
    [[ "${FAKE_MERGE_LANDS:-1}" == 1 ]] && touch "${FAKE_GH_MERGED}"
    exit "${FAKE_MERGE_RC:-0}"
    ;;
  "pr view")
    if [[ " $* " == *" state "* ]]; then
      if [[ -f "${FAKE_GH_MERGED}" ]]; then echo MERGED; else echo OPEN; fi
    else
      echo abcdef1234567
    fi
    ;;
  *)
    echo "fake gh: unexpected: $*" >&2
    exit 1
    ;;
esac
EOF
chmod +x "${WORK}/fakebin/gh"
run_fake_gh() {
  rm -f "${WORK}/merged" "${WORK}/gh.log"
  PATH="${WORK}/fakebin:${PATH}" FAKE_GH_LOG="${WORK}/gh.log" FAKE_GH_MERGED="${WORK}/merged" \
    FAKE_CI_CONCLUSION="$1" SYNC_CLAUDE_POLL=0 run --base "${B}"
}
fresh_home
local_edits
run_fake_gh success
check "ci passed, smoke failed: exit 0" rc_is 0
check "it merges" test -f "${WORK}/merged"
check "it waits on the ci.yml run for the synced commit" grep -q "run list --workflow ci.yml --commit" "${WORK}/gh.log"
check "it names the failed check that did not gate" out_has "do not gate: smoke \\(universal:6\\)"
fresh_home
local_edits
run_fake_gh failure
check "ci failed: exit 1" rc_is 1
check "it merges nothing" test ! -f "${WORK}/merged"
check "it says the ci workflow failed" out_has "CI \\(ci.yml\\) ended 'failure'"

echo "9. a merge that errors after landing is a merge"
fresh_home
local_edits
FAKE_MERGE_RC=1 run_fake_gh success
check "gh errored but the PR merged: exit 0" rc_is 0
check "it says it carried on" out_has "is merged; carrying on"
check "it records the new base" out_has "Base is now"
check "it never asks gh to delete the branch" bash -c "! grep -q -- '--delete-branch' '${WORK}/gh.log'"
fresh_home
local_edits
FAKE_MERGE_RC=1 FAKE_MERGE_LANDS=0 run_fake_gh success
check "gh errored and nothing merged: exit 1" rc_is 1
check "it says the merge failed" out_has "the merge of .* failed"

echo "10. hooks register themselves"
hook_entries() {
  python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(sum('block-fable.py' in h.get('command','') for e in d['hooks']['PreToolUse'] for h in e['hooks']))" \
    "${WORK}/home/.claude/settings.json"
}
fresh_home
echo '{"model": "opus"}' >"${WORK}/home/.claude/settings.json"
git -C "${WORK}/repo" reset -q --hard "${B}"
run --base "${B}"
check "exit 0" rc_is 0
check "the sync says it registered the hook" out_has "hooks/block-fable.py: hook registered"
check "settings.json holds the hook once" test "$(hook_entries)" == 1
check "and keeps its other settings" grep -q '"model": "opus"' "${WORK}/home/.claude/settings.json"
run
check "a second sync: already registered" out_has "hooks/block-fable.py: hook already registered"
check "still once" test "$(hook_entries)" == 1
echo '{ not json' >"${WORK}/home/.claude/settings.json"
run
check "a broken settings.json: still exit 0" rc_is 0
check "and a note says the hook could not register" out_has "note: hooks/block-fable.py could not register"
check "the broken file is left as it was" grep -q "not json" "${WORK}/home/.claude/settings.json"

echo "11. the rename from sync-skills"
has_ref() { git -C "${WORK}/repo" rev-parse -q --verify "$1" >/dev/null; }
fresh_home
git -C "${WORK}/repo" reset -q --hard "${B}"
git -C "${WORK}/repo" update-ref refs/sync-skills/base "${B}"
echo "old command" >"${WORK}/home/.claude/commands/sync-skills.md"
echo "old script" >"${WORK}/home/.claude/scripts/sync-skills.sh"
run --dry-run
check "a dry run reads the old ref: exit 0" rc_is 0
check "and plans against it (no conflicts)" bash -c "! grep -q '^  conflict' '${WORK}/out'"
check "a dry run leaves the old ref" has_ref refs/sync-skills/base
check "and writes no new one" bash -c "! git -C '${WORK}/repo' rev-parse -q --verify refs/sync-claude/base >/dev/null"
check "and keeps the old files" test -f "${WORK}/home/.claude/scripts/sync-skills.sh"
run
check "a real run: exit 0" rc_is 0
check "it says it moved the base" out_has "base moved from refs/sync-skills/base to refs/sync-claude/base"
check "the old ref is gone" bash -c "! git -C '${WORK}/repo' rev-parse -q --verify refs/sync-skills/base >/dev/null"
check "the new ref is at origin/main" base_is_origin
check "the old command is removed" test ! -e "${WORK}/home/.claude/commands/sync-skills.md"
check "the old script is removed" test ! -e "${WORK}/home/.claude/scripts/sync-skills.sh"
check "a copy of each is kept" bash -c "ls '${WORK}'/state/sync-claude/backups/*-renamed/scripts/sync-skills.sh >/dev/null"

for wt in $(git -C "${WORK}/repo" worktree list --porcelain | awk '/^worktree /{print $2}' | tail -n +2); do
  git -C "${WORK}/repo" worktree remove --force "${wt}"
done

if [[ "${fail}" -ne 0 ]]; then
  echo "sync-claude: FAILED"
  exit 1
fi
echo "sync-claude: all checks passed"
