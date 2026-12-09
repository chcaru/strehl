#!/bin/sh
# Razor lane: render arms of M1 one at a time (render.py takes and frees render.lock per render).
# Each arm switches one stage off against the desktop's settings; outputs in
# C:/strehl-scratch/sw/fix2-razor/out/<tag>/ (master.tiff BT.709 linear, result.tiff sRGB, log.txt).
M1='D:\StrehlCaptures\stack-1796815577662-6379'
cd "$(dirname "$0")"
run() { tag=$1; shift; python render.py "$tag" "$M1" --master "$@"; }
run m1-default
run m1-glint-off STREHL_GLINT_LAYER=off
run m1-restore-off STREHL_OPTICAL_RESTORE=off
run m1-carry-raw STREHL_CARRY_RGB=raw
run m1-ca-off STREHL_FIX_CA=off
run m1-refine-off STREHL_REFINE_CA=off
run m1-hl-off STREHL_HIGHLIGHT_FUSION=off
run m1-knee-off STREHL_GAMUT_KNEE=off
run m1-member1 STREHL_PIXEL_SHIFT=member1
run m1-minimal STREHL_GLINT_LAYER=off STREHL_OPTICAL_RESTORE=off STREHL_CARRY_RGB=raw STREHL_FIX_CA=off STREHL_HIGHLIGHT_FUSION=off STREHL_GAMUT_KNEE=off
