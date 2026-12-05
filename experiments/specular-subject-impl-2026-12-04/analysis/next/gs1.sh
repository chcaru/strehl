#!/usr/bin/env bash
# Item 3 (GS1 then GS2) on the CPU fold, in-focus map cached; and GR1's cap at 4 and 2.5.
set -e
A="$(dirname "$0")"
CLI=C:/strehl-scratch/next/bin/cli-s.exe
python "$A/run.py" r-carry4 scarab later "$CLI" STREHL_RESTORE_GLINTS=carry STREHL_RESTORE_GLINTS_CAP=4
python "$A/run.py" r-carry2 scarab later "$CLI" STREHL_RESTORE_GLINTS=carry STREHL_RESTORE_GLINTS_CAP=2.5
python "$A/run.py" s-base scarab later "$CLI" STREHL_GPU_FOLD=off
python "$A/run.py" s-prior scarab later "$CLI" STREHL_GPU_FOLD=off STREHL_FUSION=prior
python "$A/run.py" s-surface scarab later "$CLI" STREHL_GPU_FOLD=off STREHL_FUSION=surface \
  STREHL_FUSION_DUMP=C:/strehl-scratch/next/scarab-depth.f32
python "$A/run.py" ws-base wing later "$CLI" STREHL_GPU_FOLD=off
python "$A/run.py" ws-surface wing later "$CLI" STREHL_GPU_FOLD=off STREHL_FUSION=surface \
  STREHL_FUSION_DUMP=C:/strehl-scratch/next/wing-depth.f32
