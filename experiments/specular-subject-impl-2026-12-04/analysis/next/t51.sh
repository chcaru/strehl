#!/usr/bin/env bash
# Rule 51 for the third round's defaults: GR1 (STREHL_RESTORE_GLINTS=carry) and the engine's gamut knee
# (STREHL_GAMUT_KNEE=on), against both off on the same build; and both off against the build before (cli-g,
# second-round defaults) for pixel identity. Later renders (warp maps cached), GPU fold unless stated.
set -e
A="$(dirname "$0")"
K=C:/strehl-scratch/next/bin/cli-k.exe
G=C:/strehl-scratch/next/bin/cli-g.exe
OFF="STREHL_RESTORE_GLINTS=guard STREHL_GAMUT_KNEE=off"
NEXT_KEEP_OUTPUT=1 python "$A/run.py" t-before scarab later "$G"
NEXT_KEEP_OUTPUT=1 python "$A/run.py" t-off scarab later "$K" $OFF
NEXT_KEEP_OUTPUT=1 python "$A/run.py" t-def scarab later "$K"
python "$A/run.py" t-off2 scarab later "$K" $OFF
python "$A/run.py" t-def2 scarab later "$K"
python "$A/run.py" t-noknee scarab later "$K" STREHL_GAMUT_KNEE=off
python "$A/run.py" t-guard scarab later "$K" STREHL_RESTORE_GLINTS=guard
python "$A/run.py" tw-off wing later "$K" $OFF
python "$A/run.py" tw-def wing later "$K"
python "$A/run.py" tw-off2 wing later "$K" $OFF
python "$A/run.py" tw-def2 wing later "$K"
python "$A/run.py" tc-off scarab later "$K" STREHL_GPU_FOLD=off $OFF
python "$A/run.py" tc-def scarab later "$K" STREHL_GPU_FOLD=off
python "$A/run.py" twc-off wing later "$K" STREHL_GPU_FOLD=off $OFF
python "$A/run.py" twc-def wing later "$K" STREHL_GPU_FOLD=off
