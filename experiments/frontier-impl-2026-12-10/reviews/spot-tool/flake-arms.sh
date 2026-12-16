#!/usr/bin/env bash
# Review of lane spot-flake: the changed restart test under three arms, test file only, restored after.
#   as-is:          the committed test
#   frame1:         a 300 ms sleep in the test before its first poll, so the old session handles the
#                   render's end in its first frame (the failing timing)
#   frame1-nohold:  the same, with the lane's hold line removed
# usage: bash flake-arms.sh RUNS LOGDIR
set -u
RUNS=$1; LOG=$2
W=/c/strehl-scratch/impl/wt/review-spot
F=crates/strehl-ui/src/app-activities-tests.rs
T=app::activities::tests::a_queued_start_across_a_restart_keeps_the_photographs_edits_and_dots
cd "$W" || exit 1
arm() {
  name=$1
  pass=0; fail=0
  for i in $(seq 1 "$RUNS"); do
    cargo test --locked -p strehl-ui -- "$T" --exact > "$LOG/$name-$i.log" 2>&1
    code=$?
    if [ $code -eq 0 ]; then pass=$((pass+1)); else fail=$((fail+1)); fi
  done
  echo "$name: $pass pass, $fail fail; compiled $(grep -l 'Compiling strehl-ui' $LOG/$name-*.log | wc -l) time(s); first failure: $(grep -h -m1 -A2 'panicked' $LOG/$name-*.log | head -3 | tr '\n' ' ')"
}
case "${3:-all}" in nohold) ;; *) arm as-is ;; esac
python -I - "$F" <<'PY'
import sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
old = "    let queued = restored.queue.items().next().unwrap().id;\n    poll_until(&mut app, |app| app.job.is_none());"
assert s.count(old) == 1
s = s.replace(old, "    let queued = restored.queue.items().next().unwrap().id;\n    std::thread::sleep(Duration::from_millis(300));\n    poll_until(&mut app, |app| app.job.is_none());")
open(p, "w", encoding="utf-8", newline="\n").write(s)
PY
case "${3:-all}" in nohold) ;; *) arm frame1 ;; esac
python -I - "$F" <<'PY'
import sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
old = "    // over the file written below (lane spot-flake).\n    app.activity_hub.queue.paused = true;\n"
assert s.count(old) == 1
open(p, "w", encoding="utf-8", newline="\n").write(s.replace(old, "    // over the file written below (lane spot-flake).\n"))
PY
arm frame1-nohold
git checkout -- "$F"
git status --short -- crates
