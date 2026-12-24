#!/usr/bin/env bash
# Review lane: cargo with the round's settings.   cargo.sh <log name> <cargo arguments>
set -u
S=/c/strehl-scratch/impl/qf-review-glintring
name=$1; shift
free=$(df -BG --output=avail /c | tail -1 | tr -dc 0-9)
if [ "$free" -lt 105 ]; then echo "C: has ${free} GB free: not starting"; exit 9; fi
if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet flag: not starting"; exit 8; fi
for v in $(env | sed -n 's/^\(\(STREHL\|RAYON\)_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
export CARGO_TARGET_DIR='G:\strehl-work\qf-review-glintring\target'
export CARGO_BUILD_JOBS=6 CARGO_INCREMENTAL=0
export NASM='<nasm.exe>'
export PATH="<nasm folder>:$PATH"
export LOCALAPPDATA='C:\strehl-scratch\impl\qf-review-glintring\local'
mkdir -p "$S/checks" "$S/local"
cd /c/strehl-scratch/impl/wt/qf-review-glintring || exit 8
log=$S/checks/$name.log
{ git log --oneline -1; git status --short | head -20; echo "cargo $*"; } > "$log"
cargo "$@" >> "$log" 2>&1
e=$?
echo "$name exit $e compiling $(grep -c 'Compiling' "$log") errors $(grep -c '^error' "$log")" | tee -a "$S/checks/summary.txt"
exit $e
