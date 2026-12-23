# clippy on the crates this candidate touches and their users, then every small suite; cli and ui suites are built here and run under the lock.
S=/c/strehl-scratch/impl/qf-c25; C="bash $S/cargo25.sh"
find /c/strehl-scratch/impl/wt/qf-c25/crates -name '*.rs' -exec touch {} +
for c in core gpu cli ui raw; do $C clippy-$c clippy --locked --keep-going -p strehl-$c --all-targets --no-deps -- -D warnings; done
for c in core gpu edit plugin raw-codec capture; do $C test-$c test --locked --no-fail-fast -p strehl-$c -- --test-threads 6; done
$C test-raw test --locked --no-fail-fast -p strehl-raw --lib --bins --tests -- --test-threads 6
$C tbuild-cli test --locked -p strehl-cli --lib --bins --tests --no-run
$C tbuild-ui test --locked -p strehl-ui --no-run
echo suites over
