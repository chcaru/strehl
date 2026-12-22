#!/usr/bin/env bash
# usage: install-review.sh <checkout name>
# Copies the review's test files into a scratch checkout and adds their module lines (once).
set -eu
name="$1"
src=/c/strehl-scratch/impl/qf-review-plugretry/$name/crates/strehl-capture/src
rev=/c/strehl-scratch/impl/wt/qf-review-plugretry/experiments/quality-fixes-2026-12-18/reviews/qf-plugretry
case "$name" in
  base*) cp "$rev/review-base-power-tests.rs" "$src/review-base-power-tests.rs"
         cp "$rev/review-base-worker-tests.rs" "$src/review-base-worker-tests.rs"
         grep -q review_base_power_tests "$src/power.rs" || printf '\n#[cfg(test)]\n#[path = "review-base-power-tests.rs"]\nmod review_base_power_tests;\n' >> "$src/power.rs"
         grep -q review_base_worker_tests "$src/worker.rs" || printf '\n#[cfg(test)]\n#[path = "review-base-worker-tests.rs"]\nmod review_base_worker_tests;\n' >> "$src/worker.rs"
         ;;
  *)     cp "$rev/review-power-tests.rs" "$src/review-power-tests.rs"
         cp "$rev/review-worker-tests.rs" "$src/review-worker-tests.rs"
         grep -q review_power_tests "$src/power.rs" || printf '\n#[cfg(test)]\n#[path = "review-power-tests.rs"]\nmod review_power_tests;\n' >> "$src/power.rs"
         grep -q review_worker_tests "$src/worker.rs" || printf '\n#[cfg(test)]\n#[path = "review-worker-tests.rs"]\nmod review_worker_tests;\n' >> "$src/worker.rs"
         ;;
esac
git -C /c/strehl-scratch/impl/qf-review-plugretry/$name status --short
