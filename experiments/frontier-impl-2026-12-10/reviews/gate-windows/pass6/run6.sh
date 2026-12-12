cd /c/strehl-scratch/impl/review-gate8
E=C:/strehl-scratch/impl/review-gate8/strehl-tip.exe
w() { while [ -e C:/strehl-scratch/impl/locks/quiet.flag ] || tasklist | grep -qi wow.exe; do sleep 30; done; }
echo "g-tip-unset | C:/strehl-scratch/impl/rig/caps/day2/stack-1797014497191-1156 | fresh |" > p1.txt
echo "g-tip-witness | C:/strehl-scratch/impl/rig/caps/day2/stack-1797014497191-1156 | fresh | STREHL_PIXEL_SHIFT_OFFSETS=witness" >> p1.txt
python runq.py p1.txt $E runs.log
for a in "b5-seed C:/strehl-scratch/impl/rig/caps/stack-1796952361956-8919 " "b6-seed C:/strehl-scratch/impl/rig/caps/stack-1796952647213-8919 " "b5-wit C:/strehl-scratch/impl/rig/caps/stack-1796952361956-8919 STREHL_PIXEL_SHIFT_OFFSETS=witness" "b6-wit C:/strehl-scratch/impl/rig/caps/stack-1796952647213-8919 STREHL_PIXEL_SHIFT_OFFSETS=witness"; do
  set -- $a; w; python render.py $1 $E $2 STORE_IN=C:/strehl-scratch/impl/wt/review-gate/experiments/frontier-impl-2026-12-10/restore-gear/results/round5/store-product-screened.json $3 >> runs.log 2>&1
done
