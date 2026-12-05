#!/usr/bin/env bash
# Installs the launchd agent that runs autocommit.sh in this repo every ten
# minutes. Run it again after moving the repo or changing how node is installed.
#
#   tools/autocommit/install.sh
#
# To stop it: tools/autocommit/uninstall.sh
set -euo pipefail

LABEL=ai.bottomuplabs.notebooks-autocommit
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
target="$HOME/Library/LaunchAgents/$LABEL.plist"

for tool in git node; do
  command -v "$tool" >/dev/null || { echo "install: $tool is not on PATH" >&2; exit 1; }
done
# launchd starts with almost no PATH: give the agent where git and node are now.
path="$(dirname "$(command -v node)"):$(dirname "$(command -v git)"):/usr/bin:/bin"

mkdir -p "$(dirname "$target")"
sed -e "s#@REPO@#$repo#g" -e "s#@PATH@#$path#g" "$here/$LABEL.plist" >"$target"

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$target"
echo "installed: $target"
echo "it runs every 10 minutes; what it did is in ~/Library/Logs/notebooks-autocommit.log"
