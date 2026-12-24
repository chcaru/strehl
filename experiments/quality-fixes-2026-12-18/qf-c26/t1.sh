# candidate 26, step 2, on bcb605ca0: the workspace's other targets, then the four suites. cli and ui suites are built here and run under the lock.
C="bash /c/strehl-scratch/impl/qf-c26/cargo26.sh"
wait_flag() { while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 60; done; }
wait_flag; $C ws-build build --locked --release --workspace --keep-going
wait_flag; $C ex-cli check --locked --keep-going -p strehl-cli --examples
for c in core edit; do wait_flag; $C test-$c test --locked --no-fail-fast -p strehl-$c -- --test-threads 6; done
wait_flag; $C tbuild-cli test --locked -p strehl-cli --lib --bins --tests --no-run
wait_flag; $C tbuild-ui test --locked -p strehl-ui --no-run
echo t1 over
