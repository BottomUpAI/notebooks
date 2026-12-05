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

start "the remote is ahead: commits locally, does not push, never rewrites"
git clone -q "$ROOT/origin.git" "$ROOT/other" && (cd "$ROOT/other" && git config user.email o@example.com && git config user.name O && echo theirs > nes/theirs.py && git add -A && git commit -q -m theirs && git push -q)
THEIRS=$(git -C "$ROOT/origin.git" rev-parse main)
echo two > nes/a.ipynb
run; expect_status 1; expect_out "blocked: the remote has commits this checkout lacks; pull, then it will push"
[[ $(git log -1 --format=%s) == "Auto-commit: nes (1 file)" ]] || fail "the commit was not kept locally"
expect_origin "$THEIRS"
# Once pulled, the next run pushes the waiting commit even though the tree is clean.
git pull -q --rebase
run; expect_status 0; expect_out "pushed: "; expect_origin "$(git rev-parse HEAD)"
git merge-base --is-ancestor "$THEIRS" HEAD || fail "their commit was lost"; pass

start "the script never uses a command that rewrites or discards work"
if grep -nE -- "git (-C [^ ]+ )?(rebase|reset|stash|clean|restore)( |$)|--force|--no-verify|push[^|;]* -f( |$)|checkout \\." <(grep -v '^[[:space:]]*#' "$SCRIPT"); then fail "found one"; fi
OUT=""; pass

echo
if [[ $failures -gt 0 ]]; then echo "$failures failed"; exit 1; fi
echo "all passed"
