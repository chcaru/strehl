#!/usr/bin/env bash
# Candidate 22's identity and timing session in units (night22.py). Only under the root's quiet flag.
if [ ! -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "no quiet.flag"; exit 3; fi
for v in $(env | grep -oE '^(STREHL_|RAYON_)[A-Za-z0-9_]*'); do unset "$v"; done
export DESK_LINE_GB=5  # the root's answer (1) of 2026-12-20: the desktop re-stack runs under the 5 GB line
exec python -I /c/strehl-scratch/impl/integration/c22/scripts/night22.py "$@"
