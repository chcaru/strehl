#!/usr/bin/env bash
# qf-depthwin2: wait until a ledger line written after line <from> matches <pattern>, then print the new lines.
#   waitfor.sh <from line> <pattern>
L=/c/strehl-scratch/impl/qf-depthwin2/ledger.txt
from="$1"; pat="$2"
until tail -n +"$((from + 1))" "$L" | grep -q -- "$pat"; do sleep 15; done
tail -n +"$((from + 1))" "$L"
