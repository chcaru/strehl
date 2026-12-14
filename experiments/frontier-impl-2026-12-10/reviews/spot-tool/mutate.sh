#!/usr/bin/env bash
# Review of lane spot-tool: break three properties one at a time and watch the lane's tests catch each.
# Each mutation is applied with sed to the worktree, the ground-spot tests run, and the file is restored
# with git checkout. usage: bash mutate.sh LOG_DIR
set -u
WT=/c/strehl-scratch/impl/wt/review-spot
LOG=$1
cd "$WT" || exit 1
run() {
  name=$1; file=$2; expr=$3
  sed -i "$expr" "$file"
  if git diff --quiet -- "$file"; then echo "$name: mutation did not apply"; return; fi
  cargo test --locked -p strehl-edit --lib ground_spots > "$LOG/mut-$name.log" 2>&1
  code=$?
  git checkout -- "$file"
  echo "$name: exit $code; $(grep -c 'Compiling strehl-edit' "$LOG/mut-$name.log") compile; $(grep -E '^test result' "$LOG/mut-$name.log")"
  grep -E '^test .* FAILED$' "$LOG/mut-$name.log" | sed 's/^/    /'
}
# 1. A cleared dot is not written black (the stage leaves the dot's pixels as the key makes them).
run no-black crates/strehl-edit/src/neighbourhood.rs '574s/o.fill(0.0);/let _ = o;/'
# 2. A cleared dot's light is not left out of the key (its kept disc stays round the black dot).
run key-keeps-dot crates/strehl-edit/src/neighbourhood.rs '492s/\*l = 0.0;/let _ = l;/'
# 3. No size limit: any lit area under the pointer is cleared, the subject included.
run no-limit crates/strehl-edit/src/ground-spots.rs '399s/if cut || b\[2\] - b\[0\] + 1 > limit || b\[3\] - b\[1\] + 1 > limit {/if false {/'
git status --short -- crates
