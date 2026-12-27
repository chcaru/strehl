. /g/strehl-work/tb-review-env/env.sh; export PYTHONNOUSERSITE=1 STREHL_TEST_TMP='G:\strehl-work\tb-review-env\tmp'
for t in judge arms compose env; do
 $S/venv/Scripts/python.exe -B $S/set.py scripts/test-bench-$t.py > $S/venv-$t.log 2>&1; echo "$t exit $? $(grep -aE '^(Ran|OK|FAILED)' $S/venv-$t.log | tr '\n' ' ')"
done
