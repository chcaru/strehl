# Review of lane expose-long, night 5: A2 and B2 as the owner's install renders them (a copy of the owner's store
# and choices, display result kept), and B2 restored at A2's own fitted cutoff (today's restoration strength).
# The arms are the lane's assembled survey runs (read only; render.py compares their listings before and after).
set -u
WT=/c/strehl-scratch/impl/wt/review-expose
SCR=C:/strehl-scratch/impl/review-expose
EXE=$SCR/bin/strehl-cli.exe
R=$WT/experiments/frontier-impl-2026-12-10/reviews/expose-long/scripts/render.py
S="STORE_IN=$SCR/seed/owner-optical-cutoffs.json CHOICES_IN=$SCR/seed/owner-optical-restore-choices.json COMPACT=0"
ARMS=C:/strehl-scratch/impl/expose-long/arms
python "$R" n5-A2 "$EXE" $ARMS/A2 $S; echo "n5-A2 rc=$?"
python "$R" n5-B2 "$EXE" $ARMS/B2 $S; echo "n5-B2 rc=$?"
python "$R" n5-B2c "$EXE" $ARMS/B2 $S STREHL_OPTICAL_RESTORE_CUTOFF=0.421,0.472,0.543; echo "n5-B2c rc=$?"
