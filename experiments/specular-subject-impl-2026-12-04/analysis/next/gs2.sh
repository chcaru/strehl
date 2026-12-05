#!/usr/bin/env bash
# GS1 second pass: surface map with the noise test on peaks and the subject level from darkest states.
# Restoration held at the old guard so the arms compare with s-base / ws-base (cli-s, guard default).
set -e
A="$(dirname "$0")"
CLI=C:/strehl-scratch/next/bin/cli-t2.exe
python "$A/run.py" s-surface2 scarab later "$CLI" STREHL_GPU_FOLD=off STREHL_RESTORE_GLINTS=guard \
  STREHL_FUSION=surface STREHL_FUSION_DUMP=C:/strehl-scratch/next/scarab-depth2.f32
python "$A/run.py" s-surface2c3 scarab later "$CLI" STREHL_GPU_FOLD=off STREHL_RESTORE_GLINTS=guard \
  STREHL_FUSION=surface STREHL_FUSION_PRIOR_CAP=3
python "$A/run.py" ws-surface2 wing later "$CLI" STREHL_GPU_FOLD=off STREHL_RESTORE_GLINTS=guard \
  STREHL_FUSION=surface STREHL_FUSION_DUMP=C:/strehl-scratch/next/wing-depth2.f32
