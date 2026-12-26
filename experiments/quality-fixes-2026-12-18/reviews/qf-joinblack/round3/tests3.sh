R=/g/strehl-work/qf-review-joinblack/r3; B=/g/strehl-work/qf-review-joinblack/bin3
cd /g/strehl-work/qf-review-joinblack/src3/crates/strehl-core
$B/core.exe one_exposure --test-threads 4 --skip probe > $R/core-rule.txt 2>&1; echo "rule's tests $?"
$B/core.exe probe_one_exposure --nocapture --test-threads 2 > $R/probe-one.txt 2>&1; echo "probes $?"
cd ../strehl-cli; for i in 1 2 3; do $B/cli-strehl_cli.exe --test-threads 4 > $R/cli-lib-$i.txt 2>&1; echo "cli library $?"; done
