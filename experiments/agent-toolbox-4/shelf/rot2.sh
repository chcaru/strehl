# How fast does a kept engine patch go stale?
# For each patch in the records: does it apply to the tree of the commit that added it (then), and to main (now)?
# Counts only whether the text fits, not whether the engine builds. Lines marked "engine" are the 20 of the note.
# Run from any folder:   bash rot2.sh REPO [COMMIT]     (COMMIT: a0133484c, main at the time of the note)
# It works on an index of its own in a temporary folder. No file of the checkout is touched.
cd "$1" || exit 1
at=${2:-a0133484c}
dir=$(mktemp -d)
export GIT_INDEX_FILE="$dir/index"
try() { git read-tree "$1" && git apply --cached --check --ignore-whitespace "$2" 2>/dev/null && echo yes || echo no; }
for p in $(git ls-tree -r --name-only "$at" experiments/quality-fixes-2026-12-18 experiments/agent-toolbox-3 | grep -E '\.(patch|diff)$'); do
  c=$(git log --diff-filter=A --format=%H -1 "$at" -- "$p")
  if grep -q '^+++ .*crates/' "$p"; then e=engine; else e=other; fi
  echo "then $(try $c "$p") | now $(try "$at" "$p") | commits to crates since $(git rev-list --count $c..$at -- crates) | $e | ${p#experiments/}"
done
rm -rf "$dir"
