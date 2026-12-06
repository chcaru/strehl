#!/usr/bin/env bash
# Round 3: rav1e tile ceiling (128/256 requested tiles, 32 threads) at
# speeds 0 and 2; libaom lossless (crf 0) at higher effort.
set -u
E=$(dirname "$0")
B=D:/avif-bench
export W=9496 H=6328 SRCNAME=src2
TAGS="-color_primaries bt2020 -color_trc smpte2084 -colorspace bt2020nc -color_range pc"
SRC="-f rawvideo -pix_fmt yuv444p10le $TAGS -s ${W}x${H} -i $B/src2.yuv"
aom() { # <cpu-used> <crf>
    local label="r3-aom-c$1-crf$2"
    bash "$E/run-arm.sh" "$label" ffmpeg -hide_banner -y $SRC -c:v libaom-av1 -usage allintra \
        -cpu-used "$1" -crf "$2" -row-mt 1 -tiles 4x4 -threads 32 -still-picture 1 \
        $TAGS -f obu "$B/$label.obu"
}
rav1e() { # <speed> <q> <tiles> <threads>
    bash "$E/run-arm.sh" "r3-asm-s$1-q$2-t$3-j$4" $B/rav1e-asm.exe $B/src2.yuv $W $H \
        "$B/r3-asm-s$1-q$2-t$3-j$4.obu" "$1" "$2" "$3" "$4"
}
aom 4 0
aom 2 0
aom 0 0
rav1e 2 1 256 32
rav1e 0 1 256 32
