#!/usr/bin/env bash
# Candidate 21, the night session on one command, only after the root has set quiet.flag and given it to this lane:
#   bash run-night21.sh [part ...]
# A thin wrapper: night21.py does the work (waits for the flag, the owner away and 27 GB before every part; marks an
# interrupted part incomplete and tries it again; resumes from the first part not done; stops if an identity fails).
set -u
S=/c/strehl-scratch/impl/integration/c21/scripts
[ -e /c/strehl-scratch/impl/locks/quiet.flag ] || { echo "no quiet.flag: the night session runs only under the root's flag"; exit 3; }
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
python -I "$S/night21.py" "$@"
