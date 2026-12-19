#!/usr/bin/env bash
# Usage: cargo.sh <tag> <cargo args...>; log in logs/<tag>.log, exit code in its last line.
set -u
tag="$1"; shift
if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet.flag present: not running"; exit 99; fi
export CARGO_BUILD_JOBS=4 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=line-tables-only
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
cd /c/strehl-scratch/impl/wt/qf-review-apcompare || exit 98
mkdir -p /c/strehl-scratch/impl/qf-review-apcompare/logs
log=/c/strehl-scratch/impl/qf-review-apcompare/logs/$tag.log
{ echo "start $(date -Is) head $(git rev-parse HEAD)"; git status --short; echo "cmd: cargo $*"; } > "$log"
cargo "$@" >> "$log" 2>&1
code=$?
echo "exit $code" >> "$log"
echo "end $(date -Is)" >> "$log"
exit $code
