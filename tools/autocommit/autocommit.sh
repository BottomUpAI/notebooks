#!/usr/bin/env bash
# Commits and pushes this repo's changes, if they are safe to publish.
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
#                 check failed, or the remote has commits this checkout lacks.
#                 Nothing is pushed; a notification says why. Exit 1.
#   pushed: <sha> everything changed is in one commit on origin/main
#
# It only ever adds a commit and pushes it: it never rewrites, discards or
# overwrites anything, here or on the remote. --dry-run changes nothing.
#
# Settings (environment):
#   SITE_DIR                  checkout of BottomUpAI/site   (default ../site)
#   AUTOCOMMIT_QUIET_SECONDS  how long a file must be unchanged   (default 120)
#   AUTOCOMMIT_LOG            (default ~/Library/Logs/notebooks-autocommit.log)
#   AUTOCOMMIT_NO_NOTIFY      set to silence the macOS notification
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"

dryrun=false
[[ ${1:-} == --dry-run ]] && dryrun=true
SITE_DIR="${SITE_DIR:-../site}"
QUIET="${AUTOCOMMIT_QUIET_SECONDS:-120}"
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
  # 2. Nothing new. A commit an earlier run couldn't push may still be waiting.
  ahead=$(git rev-list --count origin/main..HEAD 2>/dev/null || echo 0)
  [[ $ahead -gt 0 ]] || skip "clean"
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

  # 5. The site's own check of what a push would publish.
  [[ -f $CHECK ]] || blocked "no content check at $CHECK (is BottomUpAI/site checked out beside this repo?)"
  if ! problems=$(node "$CHECK" . 2>&1 >/dev/null); then
    blocked "$(head -n 1 <<<"$problems")"
  fi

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

# 7. Push, unless the remote has moved: then the commit waits here for a pull.
git fetch --quiet origin main || blocked "could not reach the remote; the commit is kept here and will be pushed next time"
if [[ $(git rev-list --count HEAD..origin/main) -gt 0 ]]; then
  blocked "the remote has commits this checkout lacks; pull, then it will push"
fi
git push --quiet origin main || blocked "the push was refused; the commit is kept here"
echo "pushed: $(git rev-parse --short HEAD)"
record "pushed: $(git rev-parse --short HEAD) $(git log -1 --format=%s)"
