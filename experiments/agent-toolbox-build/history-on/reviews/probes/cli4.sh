R=/g/strehl-work/tb-review-history-on; T() { find $R/$1-src/crates -name "*.rs" -exec touch {} +; }
while ! grep -q "^exit" $R/logs/cli-main.q; do sleep 5; done
T head; bash $R/build.sh cli-head $R/head-src test --locked --jobs 4 -p strehl-cli --no-fail-fast > $R/logs/cli-head.q 2>&1
for k in head main; do T $k; bash $R/build.sh clippy-$k $R/$k-src clippy --locked --jobs 4 -p strehl-edit -p strehl-cli -p strehl-ui --all-targets --no-deps > $R/logs/clippy-$k.q 2>&1; done
