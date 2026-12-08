#!/bin/sh
# Set up Mathlib for the Lean notebooks' later worlds, outside this repository.
#
#   sh tools/lean_mathlib.sh
#
# It makes a small Lake project beside this repository (../lean-mathlib, or $LEAN_MATHLIB_HOME),
# pinned to the Lean and the Mathlib commit the Natural Number Game uses, and fetches Mathlib's
# prebuilt files with the community cache (`lake exe cache get`). Nothing is compiled here.
# It is large (several gigabytes) and is never part of this repository. Run it again to repair it.
# tools/lean_check.py finds it in the same place; the worlds that don't need Mathlib run without it.
set -eu

here="$(cd "$(dirname "$0")/.." && pwd)"
home="${LEAN_MATHLIB_HOME:-$here/../lean-mathlib}"
mkdir -p "$home"
cd "$home"

printf 'leanprover/lean4:v4.36.0\n' > lean-toolchain
cat > lakefile.toml <<'EOF'
name = "leanMathlib"
defaultTargets = []

# The commit NNG4's lake-manifest.json pins (its tag v4.36.0).
[[require]]
name = "mathlib"
git = "https://github.com/leanprover-community/mathlib4"
rev = "fc4f59e577feb1a4956671bc04ac18aaaf8cd842"
EOF

lake update
lake exe cache get
echo "Mathlib is in $home"
