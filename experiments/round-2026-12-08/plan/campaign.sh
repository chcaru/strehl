#!/bin/sh
# Plan lane, round of 2026-12-08: the rule-51 timing campaign (plan.md section 5).
# Arms: base (origin/main d05aaee05), n1 (this lane's build, journal off), j (n1 with the
# highlight-plan journal on, reading a journal an earlier render wrote: cache tag @j). Cold j
# writes its journal into its own emptied cache (@jc). Six loaders (and four ahead) were tried
# untimed first and changed no fold wait (plan.md section 5), so they are not timed.
# One prof.py invocation, so its host-quiet hold limits (25 min held, 25 free) span the whole
# campaign; the order is interleaved by hand (ABC CBA ...).
B=C:/strehl-scratch/sw/plan/bin
cd "$(dirname "$0")"
fwd() { echo "$@"; }
rev() { r=""; for x in "$@"; do r="$x $r"; done; echo $r; }
R=""
for s in bfly scarab; do
  W="$s:gpu:warm:base $s:gpu:warm:n1 $s@j:gpu:warm:j"
  C="$s:gpu:cold:base $s:gpu:cold:n1 $s@jc:gpu:cold:j"
  R="$R $(fwd $W) $(rev $W) $(fwd $W) $(fwd $C) $(rev $C)"
done
for s in bfly scarab; do
  W="$s:cpu:warm:base $s:cpu:warm:n1 $s@j:cpu:warm:j"
  C="$s:cpu:cold:base $s:cpu:cold:n1"
  R="$R $(fwd $W) $(rev $W) $(fwd $C) $(rev $C)"
done
echo "runs: $R"
python prof.py \
  "--arm=base=$B/strehl-base.exe" "--arm=n1=$B/strehl-n1.exe" \
  "--arm=j=$B/strehl-n1.exe;STREHL_HIGHLIGHT_PLAN_JOURNAL=on" \
  --tag-prefix=t53 $R
echo campaign-finished
