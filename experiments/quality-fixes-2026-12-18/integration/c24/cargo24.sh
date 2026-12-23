#!/usr/bin/env bash
# Candidate 24: cargo on one side with the round's settings.
#     cargo24.sh head|base <cargo arguments>
# head = the worktree with target\, base = the unpacked tree of 24641cb80 with its own target-base\, so no artefact
# is shared between the sides. --locked is given by the caller. No STREHL_* or RAYON_* is inherited, and a scratch
# LOCALAPPDATA is used, so no test can reach the owner's settings.
set -u
S=/c/strehl-scratch/impl/qf-c24
side=$1; shift
free=$(df -BG --output=avail /c | tail -1 | tr -dc 0-9)
if [ "$free" -lt 112 ]; then echo "C: has ${free} GB free, under 112: not starting"; exit 9; fi
if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet flag: not starting"; exit 8; fi
for v in $(env | sed -n 's/^\(\(STREHL\|RAYON\)_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
if [ "$side" = base ]; then T=$S/base; export CARGO_TARGET_DIR='C:\strehl-scratch\impl\qf-c24\target-base'
else T=/c/strehl-scratch/impl/wt/qf-c24; export CARGO_TARGET_DIR='C:\strehl-scratch\impl\qf-c24\target'; fi
export CARGO_BUILD_JOBS=6 CARGO_INCREMENTAL=0
export NASM='C:\Users\chris\AppData\Local\bin\NASM\nasm.exe'
export PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
export LOCALAPPDATA='C:\strehl-scratch\impl\qf-c24\local'
cd "$T" || exit 8
exec cargo "$@"
