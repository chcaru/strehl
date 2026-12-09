#!/bin/bash
# s0arms.sh: unsmoothed (Python twin, --smooth=0) field files rendered by the shipped build, scarab and butterfly
O=C:/strehl-scratch/sw/placement/out; M=C:/strehl-scratch/sw/placement/maps
until grep -q "bfly-f3-reversed exit" "$1"; do sleep 30; done
python render.py scarab-s0-on D:/StrehlCaptures/stack-1796268703331-23913 --cli=C:/strehl-scratch/sw/placement/bin/strehl-placement-f4.exe \
  STREHL_OPTICAL_RESTORE=off STREHL_REUSE_CA_FROM=$O/scarab-noR/log.txt STREHL_PLACEMENT_FIELD=on STREHL_PLACEMENT_FIELD_FILE=$M/scarab-s0.field.txt 2>&1 | tail -1
python render.py bfly-s0-on D:/StrehlCaptures/stack-1796648455445-2293 --cli=C:/strehl-scratch/sw/placement/bin/strehl-placement-f4.exe \
  STREHL_OPTICAL_RESTORE=off STREHL_REUSE_CA_FROM=$O/bfly-noR/log.txt STREHL_PLACEMENT_FIELD=on STREHL_PLACEMENT_FIELD_FILE=$M/bfly-s0.field.txt 2>&1 | tail -1
