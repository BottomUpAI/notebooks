#!/usr/bin/env bash
# Keeps this checkout and GitHub in step: commits and pushes this repo's changes,
# if they are safe to publish, and pulls what others have pushed.
# A push to main publishes notebooks.bottomuplabs.ai, so nothing is committed
# unless the site's own content check passes.
#
#   tools/autocommit/autocommit.sh [--dry-run]
#
# Run every few minutes by a launchd agent (see install.sh). Each run prints one
# line and does the first of these that applies:
#
#   skip: …       not on main, a merge or rebase is in progress, nothing has
#                 changed, or a changed file was saved in the last two minutes
#   blocked: …    a private file (.env, *.jsonl) is in the tree, the content
#                 check failed, or the remote's commits can't be pulled safely
#                 (see pull below). Nothing is pushed; a notification says why.
#                 Exit 1.
#   pulled: <sha> the remote had new commits and this checkout now has them
#   pushed: <sha> everything changed is in one commit on origin/main, merged
#                 with the remote's new commits if there were any
#
# It only ever adds commits: it never rewrites, discards or overwrites work,
# here or on the remote. --dry-run changes no file and no commit.
#
# Settings (environment):
#   SITE_DIR                  checkout of BottomUpAI/site   (default ../site)
#   AUTOCOMMIT_QUIET_SECONDS  how long a file must be unchanged   (default 120)
#   AUTOCOMMIT_NOTEBOOK_SECONDS  a pull never replaces a notebook saved this
#                             recently, since it may be open   (default 3600)
#   AUTOCOMMIT_LOG            (default ~/Library/Logs/notebooks-autocommit.log)
#   AUTOCOMMIT_NO_NOTIFY      set to silence the macOS notification
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"

dryrun=false
[[ ${1:-} == --dry-run ]] && dryrun=true
SITE_DIR="${SITE_DIR:-../site}"
QUIET="${AUTOCOMMIT_QUIET_SECONDS:-120}"
NOTEBOOK_QUIET="${AUTOCOMMIT_NOTEBOOK_SECONDS:-3600}"
LOG="${AUTOCOMMIT_LOG:-$HOME/Library/Logs/notebooks-autocommit.log}"
CHECK="$SITE_DIR/sites/notebooks/scripts/check-content.mjs"

record() {
  mkdir -p "$(dirname "$LOG")"
  printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$1" >>"$LOG"
}

skip() {
  echo "skip: $1"
  exit 0
}

blocked() {
  echo "blocked: $1"
  record "blocked: $1"
  if [[ -z ${AUTOCOMMIT_NO_NOTIFY:-} ]] && command -v osascript >/dev/null; then
    # The reason is passed as an argument, never spliced into the script.
    osascript -e 'on run argv' -e 'display notification (item 1 of argv) with title "Notebooks: not committed"' -e 'end run' "$1" >/dev/null 2>&1 || true
  fi
  exit 1
}

mtime() {
  stat -f %m "$1" 2>/dev/null || stat -c %Y "$1"
}

# The site's own check of what a push would publish.
check_content() {
  local problems
  [[ -f $CHECK ]] || blocked "no content check at $CHECK (is BottomUpAI/site checked out beside this repo?)"
  if ! problems=$(node "$CHECK" . 2>&1 >/dev/null); then
    blocked "$(head -n 1 <<<"$problems")"
  fi
}

# Brings in the remote's commits: a fast-forward when nothing here is waiting to
# be pushed, a merge otherwise. Everything that could go wrong is checked before
# any file is touched, and any doubt leaves this checkout exactly as it was.
pull() {
  local path now
  now=$(date +%s)
  while IFS= read -r -d '' path; do
    [[ -e $path ]] || continue
    # A file git ignores or hasn't been told about: a merge could overwrite it.
    if ! git ls-files --error-unmatch -- "$path" >/dev/null 2>&1; then
      blocked "can't pull: the remote adds $path, which already exists here outside git"
    fi
    # Local edits git was told to overlook (tools/drill.ipynb).
    if [[ $(git ls-files -v -- "$path") == [Sa-z]\ * ]]; then
      blocked "can't pull: the remote changes $path, which is marked skip-worktree here; pull by hand"
    fi
    if [[ $path == *.ipynb ]] && (( now - $(mtime "$path") < NOTEBOOK_QUIET )); then
      blocked "not pulling yet: the remote changes $path, which was saved here in the last $((NOTEBOOK_QUIET / 60)) minutes"
    fi
  done < <(git diff -z --name-only --no-renames HEAD...origin/main)
  # A trial merge that writes no files.
  git merge-tree --write-tree HEAD origin/main >/dev/null 2>&1 ||
    blocked "can't pull: the remote's commits conflict with the ones here; merge by hand"
  if ! git -c merge.autoStash=false merge --quiet --ff --no-edit -m "Merge origin/main" origin/main >/dev/null 2>&1; then
    [[ ! -e $gitdir/MERGE_HEAD ]] || git merge --abort
    blocked "can't pull: git refused the merge; merge by hand"
  fi
}

# 1. Only on main, and never in the middle of something.
branch=$(git symbolic-ref --short -q HEAD || echo "a detached HEAD")
[[ $branch == main ]] || skip "on $branch, not main"
gitdir=$(git rev-parse --git-dir)
[[ ! -e $gitdir/MERGE_HEAD ]] || skip "a merge is in progress"
[[ ! -e $gitdir/rebase-merge && ! -e $gitdir/rebase-apply ]] || skip "a rebase is in progress"
[[ ! -e $gitdir/CHERRY_PICK_HEAD ]] || skip "a cherry-pick is in progress"
[[ ! -e $gitdir/REVERT_HEAD ]] || skip "a revert is in progress"
[[ ! -e $gitdir/BISECT_LOG ]] || skip "a bisect is in progress"

# What would be committed: changed, deleted and new files git doesn't ignore.
changed=()
while IFS= read -r -d '' path; do
  changed+=("$path")
done < <(git ls-files -z --modified --deleted --others --exclude-standard | sort -zu)
staged=$(git diff --cached --name-only)

if [[ ${#changed[@]} -eq 0 && -z $staged ]]; then
  # 2. Nothing new here. The remote may have new commits, and a commit an earlier
  # run couldn't push may still be waiting.
  if ! git fetch --quiet origin main 2>/dev/null; then
    ahead=$(git rev-list --count origin/main..HEAD 2>/dev/null || echo 0)
    [[ $ahead -gt 0 ]] || skip "clean (could not reach the remote)"
    blocked "could not reach the remote; the commit is kept here and will be pushed next time"
  fi
  ahead=$(git rev-list --count origin/main..HEAD)
  behind=$(git rev-list --count HEAD..origin/main)
  [[ $ahead -gt 0 || $behind -gt 0 ]] || skip "clean"
  if [[ $ahead -eq 0 ]]; then
    if $dryrun; then
      echo "would pull: $behind commit(s)"
      exit 0
    fi
    pull
    echo "pulled: $(git rev-parse --short HEAD)"
    record "pulled: $(git rev-parse --short HEAD) ($behind commit(s))"
    exit 0
  fi
else
  # 3. Not while a file is still being written.
  now=$(date +%s)
  for path in ${changed[@]+"${changed[@]}"}; do
    [[ -e $path ]] || continue
    if (( now - $(mtime "$path") < QUIET )); then
      skip "still being edited ($path)"
    fi
  done

  # 4. Never a private file, whatever the check says.
  for path in ${changed[@]+"${changed[@]}"} $staged; do
    name=$(basename "$path")
    if [[ $name == .env || $name == .env.* || $name == *.jsonl ]]; then
      blocked "private file $path must not be committed here (move it out of the repo, or ignore it)"
    fi
  done

  # 5. Nothing is committed unless it could be published.
  check_content

  # 6. One commit, named for the subjects it touches.
  files=$( { printf '%s\n' ${changed[@]+"${changed[@]}"}; [[ -z $staged ]] || echo "$staged"; } | sort -u | sed '/^$/d')
  count=$(wc -l <<<"$files" | tr -d ' ')
  subjects=$(sed 's#/.*##' <<<"$files" | sort -u | paste -sd, - | sed 's/,/, /g')
  noun=files
  [[ $count == 1 ]] && noun=file
  message="Auto-commit: $subjects ($count $noun)"
  if $dryrun; then
    echo "would commit: $message"
    exit 0
  fi
  git add -A
  git commit --quiet -m "$message"
fi

if $dryrun; then
  echo "would push: $(git rev-parse --short HEAD)"
  exit 0
fi

# 7. Push, after merging whatever the remote has that this checkout lacks. If that
# can't be done safely the commit waits here.
git fetch --quiet origin main || blocked "could not reach the remote; the commit is kept here and will be pushed next time"
if [[ $(git rev-list --count HEAD..origin/main) -gt 0 ]]; then
  pull
fi
check_content   # again: a merge, or a commit left waiting, hasn't been checked as it now stands
git push --quiet origin main || blocked "the push was refused; the commit is kept here"
echo "pushed: $(git rev-parse --short HEAD)"
record "pushed: $(git rev-parse --short HEAD) $(git log -1 --format=%s)"
