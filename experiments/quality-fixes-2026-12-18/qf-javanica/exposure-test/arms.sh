source C:/strehl-scratch/impl/qf-javanica/rig2.sh; H=C:/strehl-scratch/impl/qf-javanica
$J pass A "$DEADLINE" || exit 1
grep -qa " A ended complete" $JAV_BASE/jav.log || { echo "arm A not complete: stopping here"; $J beat 5; exit 1; }
$J expose 100 16384010 800 4 && python -B $H/ecoff.py && $J pass B "$DEADLINE"
$J release
$J beat 6
