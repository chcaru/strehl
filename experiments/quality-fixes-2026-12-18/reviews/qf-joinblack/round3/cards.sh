cd /g/strehl-work/qf-review-joinblack/src3/crates/strehl-gpu; B=/g/strehl-work/qf-review-joinblack/bin3; R=/g/strehl-work/qf-review-joinblack/r3
$B/gpu-strehl_gpu.exe probe_drain --ignored --nocapture --test-threads 1 > $R/drain.txt 2>&1; echo "drain $?"
$B/gpu-strehl_gpu.exe --test-threads 4 > $R/gpu-lib.txt 2>&1; echo "gpu lib $?"
$B/gpu-strehl_gpu.exe --ignored --test-threads 1 > $R/gpu-ignored.txt 2>&1; echo "gpu ignored $?"
for t in $(ls $B/gpu-*.exe | grep -v strehl_gpu); do $t --test-threads 1 > $R/$(basename $t .exe).txt 2>&1; echo "$(basename $t) $?"; $t --ignored --test-threads 1 >> $R/$(basename $t .exe).txt 2>&1; echo "$(basename $t) ignored $?"; done
f=0; for i in $(seq 40); do $B/gpu-strehl_gpu.exe upload_tests support_tests --skip probe > $R/race.tmp 2>&1 || { f=$((f+1)); cp $R/race.tmp $R/race-failed-$i.txt; }; done; echo "race tests failed $f of 40"
f=0; for i in $(seq 10); do $B/gpu-strehl_gpu.exe --include-ignored > $R/race.tmp 2>&1 || { f=$((f+1)); cp $R/race.tmp $R/all-failed-$i.txt; }; done; echo "whole library, all tests at once, failed $f of 10"
