R=/g/strehl-work/tb-review-history-on
bash $R/build.sh cli-head $R/head-src test --locked --jobs 4 -p strehl-cli --no-fail-fast > $R/logs/cli-head.q 2>&1
bash $R/build.sh clippy-head $R/head-src clippy --locked --jobs 4 -p strehl-edit -p strehl-cli -p strehl-ui --all-targets --no-deps > $R/logs/clippy-head.q 2>&1
bash $R/build.sh cli-main $R/main-src test --locked --jobs 4 -p strehl-cli --no-fail-fast > $R/logs/cli-main.q 2>&1
bash $R/build.sh clippy-main $R/main-src clippy --locked --jobs 4 -p strehl-edit -p strehl-cli -p strehl-ui --all-targets --no-deps > $R/logs/clippy-main.q 2>&1
