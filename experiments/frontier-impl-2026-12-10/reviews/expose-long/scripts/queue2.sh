# Review of lane expose-long, second queue: B6-d again (a repeat, and its display result kept), and the same
# session's 2 s step-20 product stack D with its 0.2 s rungs, fused (default) and not fused.
set -u
WT=/c/strehl-scratch/impl/wt/review-expose
SCR=C:/strehl-scratch/impl/review-expose
EXE=$SCR/bin/strehl-cli.exe
R=$WT/experiments/frontier-impl-2026-12-10/reviews/expose-long/scripts/render.py
STORE=$WT/experiments/frontier-impl-2026-12-10/restore-gear/results/round5/store-product-screened.json
C=C:/strehl-scratch/impl/rig/caps
python "$R" B6-d2 "$EXE" $C/stack-1796952647213-8919 STORE_IN=$STORE COMPACT=0; echo "B6-d2 rc=$?"
python "$R" D-f "$EXE" $C/stack-1796949550043-8919; echo "D-f rc=$?"
python "$R" D-fo "$EXE" $C/stack-1796949550043-8919 STREHL_HIGHLIGHT_FUSION=off; echo "D-fo rc=$?"
