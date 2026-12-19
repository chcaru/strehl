#!/usr/bin/env bash
# Candidate 20, step 2 (rule 51): only after the root has said the quiet.flag is this lane's.
#   bash run-step2.sh [part ...]
# A thin wrapper: step2.py does the work (waits for the owner away, 33 GB and the flag before every part; marks an
# interrupted part incomplete for that part only and tries it again; resumes from the first part not done).
set -u
C=/c/strehl-scratch/impl/integration/c20
[ -e /c/strehl-scratch/impl/locks/quiet.flag ] || { echo "no quiet.flag: step 2 runs only under the root's flag"; exit 3; }
for v in $(env | sed -n 's/^\(STREHL_[A-Z0-9_]*\)=.*/\1/p'); do unset "$v"; done
python -I "$C/step2.py" "$@"
