#!/usr/bin/env bash
# Candidate 25: cargo with the round's settings, in the worktree and the lane's own target folder.
#     cargo25.sh <log name> <cargo arguments>
# No STREHL_* or RAYON_* is inherited; a scratch LOCALAPPDATA, so no test can reach the owner's settings.
set -u
S=/c/strehl-scratch/impl/qf-c25
name=$1; shift
free=$(df -BG --output=avail /c | tail -1 | tr -dc 0-9)
if [ "$free" -lt 112 ]; then echo "C: has ${free} GB free, under 112: not starting"; exit 9; fi
if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet flag: not starting"; exit 8; fi
for v in $(env | sed -n 's/^\(\(STREHL\|RAYON\)_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
export CARGO_TARGET_DIR=${C25_TARGET:-'G:\strehl-work\qf-c25\target'}
export CARGO_BUILD_JOBS=6 CARGO_INCREMENTAL=0
export NASM='C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export LOCALAPPDATA='C:\strehl-scratch\impl\qf-c25\local'
cd "${C25_TREE:-/c/strehl-scratch/impl/wt/qf-c25}" || exit 8
log=$S/checks/$name.log
{ date +"start %F %H:%M:%S"; git log --oneline -1; git status --short | head -20; echo "cargo $*"; } > "$log"
cargo "$@" >> "$log" 2>&1
e=$?
echo "$(date +%H:%M:%S) $name exit $e compiling $(grep -c 'Compiling strehl' "$log") checking $(grep -c 'Checking strehl' "$log") errors $(grep -c '^error' "$log") $(grep -E '^test result' "$log" | awk '{p+=$4; f+=$6; i+=$8} END {if (NR) print "passed " p " failed " f " ignored " i}')" | tee -a "$S/checks/summary.txt"
exit $e
