R=/g/strehl-work/tb-review-history-on
for k in head main; do bash $R/build.sh cli-$k $R/$k-src test --locked --jobs 4 -p strehl-cli --no-fail-fast > $R/logs/cli-$k.q 2>&1; done
for k in head main; do bash $R/build.sh clippy-$k $R/$k-src clippy --locked --jobs 4 -p strehl-edit -p strehl-cli -p strehl-ui --all-targets --no-deps > $R/logs/clippy-$k.q 2>&1; done
