#!/usr/bin/env bash
# Tests for tools/autocommit/autocommit.sh. Each case runs in a scratch clone
# with a local bare "origin" and a stand-in for the site's content check.
#
#   bash tests/autocommit.test.sh
set -uo pipefail

SCRIPT="$(cd "$(dirname "$0")/.." && pwd)/tools/autocommit/autocommit.sh"
failures=0
failed_before=0
case_name=""

start() {
  case_name=$1
  failed_before=$failures
  ROOT=$(mktemp -d)
  git init -q --bare -b main "$ROOT/origin.git"
  git clone -q "$ROOT/origin.git" "$ROOT/work" 2>/dev/null
  cd "$ROOT/work" || exit 1
  git config user.email t@example.com
  git config user.name T
  git checkout -q -b main 2>/dev/null || true
  mkdir -p nes shaders
  echo one > nes/a.ipynb
  git add -A && git commit -q -m init && git push -q -u origin main
  # A stand-in site checkout whose check passes, or fails with STUB_PROBLEM.
  mkdir -p "$ROOT/site/sites/notebooks/scripts"
  cat > "$ROOT/site/sites/notebooks/scripts/check-content.mjs" <<'JS'
if (process.env.STUB_PROBLEM) { console.error(process.env.STUB_PROBLEM); console.error("a second problem"); process.exit(1); }
console.log("1 subject, 1 published, 0 drafts, 0 unlisted");
JS
  export SITE_DIR="$ROOT/site" AUTOCOMMIT_LOG="$ROOT/log" AUTOCOMMIT_NO_NOTIFY=1 AUTOCOMMIT_QUIET_SECONDS=0
  unset STUB_PROBLEM
  START_HEAD=$(git rev-parse HEAD)
}

run() {
  OUT=$(bash "$SCRIPT" "$@" 2>&1)
  STATUS=$?
}

fail() {
  failures=$((failures + 1))
  echo "FAIL $case_name: $1"
  echo "     output: $OUT"
}

expect_status() { [[ $STATUS == "$1" ]] || fail "exit $STATUS, expected $1"; }
expect_out() { [[ $OUT == *"$1"* ]] || fail "output lacks '$1'"; }
expect_no_commit() { [[ $(git rev-parse HEAD) == "$START_HEAD" ]] || fail "a commit was made"; }
expect_origin() { [[ $(git -C "$ROOT/origin.git" rev-parse main) == "$1" ]] || fail "origin is at $(git -C "$ROOT/origin.git" rev-parse --short main), expected ${1:0:7}"; }
pass() { [[ $failures -gt $failed_before ]] || echo "ok $case_name"; }

start "not on main: does nothing"
git checkout -q -b feature && echo two > nes/a.ipynb
run; expect_status 0; expect_out "skip: on feature, not main"; expect_no_commit; pass

start "a merge in progress: does nothing"
echo two > nes/a.ipynb && touch .git/MERGE_HEAD
run; expect_status 0; expect_out "skip: a merge is in progress"; expect_no_commit; pass

start "a rebase in progress: does nothing"
echo two > nes/a.ipynb && mkdir .git/rebase-merge
run; expect_status 0; expect_out "skip: a rebase is in progress"; expect_no_commit; pass

start "nothing changed: does nothing"
run; expect_status 0; expect_out "skip: clean"; expect_no_commit
[[ ! -e $AUTOCOMMIT_LOG ]] || fail "a quiet run wrote to the log"; pass

start "a file saved moments ago: waits"
echo two > nes/a.ipynb
AUTOCOMMIT_QUIET_SECONDS=120 run; expect_status 0; expect_out "skip: still being edited (nes/a.ipynb)"; expect_no_commit; pass

start "the content check fails: commits nothing and says why"
echo two > nes/a.ipynb
STUB_PROBLEM="nes/index.yaml: 00-a: complete needs a completed date" run
expect_status 1; expect_out "blocked: nes/index.yaml: 00-a: complete needs a completed date"; expect_no_commit
grep -q "blocked: nes/index.yaml" "$AUTOCOMMIT_LOG" || fail "the block is not in the log"; pass

start "the site checkout is missing: commits nothing"
echo two > nes/a.ipynb
SITE_DIR="$ROOT/nowhere" run; expect_status 1; expect_out "blocked: no content check at"; expect_no_commit; pass

start "a private file: commits nothing"
echo two > nes/a.ipynb && echo KEY=1 > .env && echo '{}' > shaders/drill.jsonl
run; expect_status 1; expect_out "blocked: private file .env"; expect_no_commit; pass

start "--dry-run: says what it would do and changes nothing"
echo two > nes/a.ipynb
run --dry-run; expect_status 0; expect_out "would commit: Auto-commit: nes (1 file)"; expect_no_commit
[[ -n $(git status --porcelain) ]] || fail "the working tree was changed"; expect_origin "$START_HEAD"; pass

start "changes that pass: one commit, pushed"
echo two > nes/a.ipynb && echo new > shaders/b.ipynb && echo x > shaders/c.py
run; expect_status 0; expect_out "pushed: "
[[ $(git log -1 --format=%s) == "Auto-commit: nes, shaders (3 files)" ]] || fail "message was '$(git log -1 --format=%s)'"
[[ -z $(git status --porcelain) ]] || fail "the tree is not clean"
expect_origin "$(git rev-parse HEAD)"
git merge-base --is-ancestor "$START_HEAD" "$(git -C "$ROOT/origin.git" rev-parse main)" || fail "origin's history was rewritten"
grep -q "pushed: " "$AUTOCOMMIT_LOG" || fail "the push is not in the log"
run; expect_out "skip: clean"; pass

start "a deleted and a renamed file are committed too"
git mv nes/a.ipynb nes/renamed.ipynb && echo keep > shaders/k.py && git add -A && git commit -q -m more && git push -q && START_HEAD=$(git rev-parse HEAD)
rm shaders/k.py
run; expect_status 0; expect_out "pushed: "; [[ -z $(git status --porcelain) ]] || fail "the tree is not clean"; pass

# Someone else pushes: theirs <path> <content>
theirs() {
  [[ -d $ROOT/other ]] || git clone -q "$ROOT/origin.git" "$ROOT/other"
  (cd "$ROOT/other" && git config user.email o@example.com && git config user.name O && git pull -q &&
    mkdir -p "$(dirname "$1")" && echo "$2" > "$1" && git add -A -f && git commit -q -m theirs && git push -q)
  THEIRS=$(git -C "$ROOT/origin.git" rev-parse main)
}
age() { touch -t 202601010000 "$1"; }
expect_kept() { [[ $(cat "$1") == "$2" ]] || fail "$1 is '$(cat "$1")', expected '$2'"; }
expect_settled() { [[ ! -e .git/MERGE_HEAD && -z $(git status --porcelain) ]] || fail "the tree was left unsettled"; }

start "the remote is ahead, nothing waiting here: catches up"
theirs nes/theirs.py theirs
run --dry-run; expect_status 0; expect_out "would pull: 1 commit(s)"; expect_no_commit
run; expect_status 0; expect_out "pulled: "; expect_kept nes/theirs.py theirs
[[ $(git rev-parse HEAD) == "$THEIRS" ]] || fail "not a fast-forward"
grep -q "pulled: " "$AUTOCOMMIT_LOG" || fail "the pull is not in the log"
expect_origin "$THEIRS"; expect_settled
run; expect_out "skip: clean"; pass

start "the remote is ahead and there are changes here: merges and pushes both"
theirs nes/theirs.py theirs
echo two > nes/a.ipynb
run; expect_status 0; expect_out "pushed: "
expect_kept nes/theirs.py theirs; expect_kept nes/a.ipynb two; expect_settled
expect_origin "$(git rev-parse HEAD)"
git merge-base --is-ancestor "$THEIRS" HEAD || fail "their commit was lost"
[[ $(git log --format=%s) == *"Auto-commit: nes (1 file)"* ]] || fail "the local commit was lost"; pass

start "a file still being edited: no pull either"
theirs nes/theirs.py theirs
echo two > nes/a.ipynb
AUTOCOMMIT_QUIET_SECONDS=120 run; expect_status 0; expect_out "skip: still being edited"; expect_no_commit
[[ ! -e nes/theirs.py ]] || fail "it pulled"; pass

start "a conflict: keeps the commit here, touches nothing, says why"
theirs nes/a.ipynb theirs
echo two > nes/a.ipynb
AUTOCOMMIT_NOTEBOOK_SECONDS=0 run; expect_status 1; expect_out "blocked: can't pull: the remote's commits conflict"
[[ $(git log -1 --format=%s) == "Auto-commit: nes (1 file)" ]] || fail "the commit was not kept locally"
expect_kept nes/a.ipynb two; expect_settled; expect_origin "$THEIRS"; pass

start "an incoming change to a notebook saved in the last hour: waits, then pulls"
theirs nes/a.ipynb theirs
run; expect_status 1; expect_out "blocked: not pulling yet: the remote changes nes/a.ipynb"; expect_no_commit; expect_kept nes/a.ipynb one
age nes/a.ipynb
run; expect_status 0; expect_out "pulled: "; expect_kept nes/a.ipynb theirs; pass

start "an incoming file that exists here but is ignored: not overwritten"
echo today.ipynb > .gitignore && git add -A && git commit -q -m ignore && git push -q && START_HEAD=$(git rev-parse HEAD)
echo mine > today.ipynb && age today.ipynb
theirs today.ipynb theirs
run; expect_status 1; expect_out "blocked: can't pull: the remote adds today.ipynb"; expect_no_commit; expect_kept today.ipynb mine; pass

start "an incoming change to a skip-worktree file: not overwritten"
git update-index --skip-worktree nes/a.ipynb && echo typed > nes/a.ipynb && age nes/a.ipynb
theirs nes/a.ipynb theirs
run; expect_status 1; expect_out "marked skip-worktree here"; expect_no_commit; expect_kept nes/a.ipynb typed; pass

start "the merged result fails the content check: not pushed, now or on the next run"
theirs nes/theirs.py theirs
cat > "$ROOT/site/sites/notebooks/scripts/check-content.mjs" <<'JS'
import { existsSync } from "node:fs";
if (existsSync("nes/theirs.py")) { console.error("merged tree is bad"); process.exit(1); }
JS
echo two > nes/a.ipynb
run; expect_status 1; expect_out "blocked: merged tree is bad"; expect_origin "$THEIRS"
run; expect_status 1; expect_out "blocked: merged tree is bad"; expect_origin "$THEIRS"; pass

start "the remote can't be reached: quiet when clean, blocked when a commit is waiting"
git remote set-url origin "$ROOT/nowhere.git"
run; expect_status 0; expect_out "skip: clean (could not reach the remote)"
echo two > nes/a.ipynb
run; expect_status 1; expect_out "blocked: could not reach the remote"
run; expect_status 1; expect_out "blocked: could not reach the remote"
git remote set-url origin "$ROOT/origin.git"
run; expect_status 0; expect_out "pushed: "; expect_origin "$(git rev-parse HEAD)"; pass

start "the script never uses a command that rewrites or discards work"
if grep -nE -- "git (-C [^ ]+ )?(rebase|reset|stash|clean|restore)( |$)|--force|--no-verify|push[^|;]* -f( |$)|checkout \\." <(grep -v '^[[:space:]]*#' "$SCRIPT"); then fail "found one"; fi
OUT=""; pass

echo
if [[ $failures -gt 0 ]]; then echo "$failures failed"; exit 1; fi
echo "all passed"
