#!/usr/bin/env bash
# qf-review-depthwin: release build of the CLI and the desktop (features unified, as the author built),
# into this worktree's own target folder. Waits while quiet.flag exists. Freezes strehl.exe as builds/<name>.
#   build.sh <name>
set -u
name="$1"
S=/c/strehl-scratch/impl/qf-review-depthwin
W=/c/strehl-scratch/impl/wt/qf-review-depthwin
log="$S/logs/build-$name.log"
while [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; do sleep 30; done
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export NASM='C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
export CARGO_TARGET_DIR='C:\strehl-scratch\impl\wt\qf-review-depthwin\target'
export CARGO_BUILD_JOBS=4 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only CARGO_PROFILE_TEST_DEBUG=line-tables-only
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
cd "$W" || exit 2
{ date; git rev-parse HEAD; git status --short -- crates Cargo.lock Cargo.toml; } > "$log"
cargo build --locked --release -p strehl-cli --bin strehl -p strehl-ui --bin strehl-ui >> "$log" 2>&1
ec=$?; echo "release build exit $ec" >> "$log"; date >> "$log"
if [ "$ec" = 0 ]; then
  mkdir -p "$S/builds/$name"
  cp target/release/strehl.exe "$S/builds/$name/strehl-cli.exe"
  python -I -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest(), sys.argv[1])" "$S/builds/$name/strehl-cli.exe" > "$S/builds/$name/sha256.txt"
  git diff HEAD -- crates > "$S/builds/$name/uncommitted.patch"
  git rev-parse HEAD >> "$S/builds/$name/sha256.txt"
fi
exit "$ec"
