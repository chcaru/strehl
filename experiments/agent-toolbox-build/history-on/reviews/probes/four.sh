cd /g/strehl-work/tb-review-history-on/mut-src/crates/strehl-ui; source /g/strehl-work/tb-review-history-on/env.sh
for m in none my-recovery my-version my-any-way my-carry; do echo "== $m"; MUTANT=$m timeout 900 ../../../probes/mut-bin/strehl_ui-7d21b412d485adc3.exe --test-threads 4 2>&1 | grep -E "^test result|FAILED|^failures" | sort -u | head -8; done
