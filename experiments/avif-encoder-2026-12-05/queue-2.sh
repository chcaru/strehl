#!/usr/bin/env bash
# Round 2 on src2.yuv: the round-1 frame cropped at offset (3, 5) to 9496x6328
# so the earlier quantizer-1 encode's transform grid no longer lines up.
# rav1e 0.8.1 with asm across efforts and quantizers; libaom 3.13.3 all-intra
# with its defaults and with delta-q/AQ off, plus true lossless.
set -u
E=$(dirname "$0")
B=D:/avif-bench
export W=9496 H=6328 SRCNAME=src2
SRC="-f rawvideo -pix_fmt yuv444p10le -color_range pc -s ${W}x${H} -i $B/src2.yuv"
aom() { # <cpu-used> <crf> [aom-params]
    local label="r2-aom-c$1-crf$2${3:+-$3}"
    label=${label//[=:]/-}
    bash "$E/run-arm.sh" "$label" ffmpeg -hide_banner -y $SRC -c:v libaom-av1 -usage allintra \
        -cpu-used "$1" -crf "$2" -row-mt 1 -tiles 4x4 -threads 32 -still-picture 1 \
        -color_primaries bt2020 -color_trc smpte2084 -colorspace bt2020nc -color_range pc \
        ${3:+-aom-params $3} -f obu "$B/$label.obu"
}
rav1e() { # <build> <speed> <q> <tiles> <threads>
    bash "$E/run-arm.sh" "r2-$1-s$2-q$3-t$4-j$5" $B/rav1e-$1.exe $B/src2.yuv $W $H \
        "$B/r2-$1-s$2-q$3-t$4-j$5.obu" "$2" "$3" "$4" "$5"
}
rav1e asm 0 1 64 32
rav1e asm 2 1 64 32
rav1e asm 4 1 64 32
rav1e asm 6 1 64 32
rav1e asm 4 4 64 32
rav1e asm 4 8 64 32
aom 6 1
aom 6 1 deltaq-mode=0:aq-mode=0
aom 4 1 deltaq-mode=0:aq-mode=0
aom 2 1 deltaq-mode=0:aq-mode=0
aom 0 1 deltaq-mode=0:aq-mode=0
aom 6 0
rav1e asm 0 1 16 16
