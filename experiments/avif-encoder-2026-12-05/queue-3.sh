#!/usr/bin/env bash
# Round 2b: libaom re-run with the raw input tagged BT.2020/PQ/full so ffmpeg
# 8.1 inserts no matrix conversion (round 2's libaom rows were converted).
# Control first: crf 0 (lossless) must decode bit-exact (maxerr=0).
set -u
E=$(dirname "$0")
B=D:/avif-bench
export W=9496 H=6328 SRCNAME=src2
TAGS="-color_primaries bt2020 -color_trc smpte2084 -colorspace bt2020nc -color_range pc"
SRC="-f rawvideo -pix_fmt yuv444p10le $TAGS -s ${W}x${H} -i $B/src2.yuv"
aom() { # <cpu-used> <crf> [aom-params]
    local label="r2b-aom-c$1-crf$2${3:+-$3}"
    label=${label//[=:]/-}
    bash "$E/run-arm.sh" "$label" ffmpeg -hide_banner -y $SRC -c:v libaom-av1 -usage allintra \
        -cpu-used "$1" -crf "$2" -row-mt 1 -tiles 4x4 -threads 32 -still-picture 1 \
        $TAGS ${3:+-aom-params $3} -f obu "$B/$label.obu"
}
aom 6 0
aom 6 1
aom 6 1 deltaq-mode=0:aq-mode=0
aom 4 1 deltaq-mode=0:aq-mode=0
aom 2 1 deltaq-mode=0:aq-mode=0
aom 0 1 deltaq-mode=0:aq-mode=0
aom 4 2 deltaq-mode=0:aq-mode=0
aom 4 4 deltaq-mode=0:aq-mode=0
