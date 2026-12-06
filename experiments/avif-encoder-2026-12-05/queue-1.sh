#!/usr/bin/env bash
# Round 1, run sequentially on an otherwise idle host (load sampled per arm).
# rav1e 0.8.1 with and without its asm feature (rav1e-noasm.exe is the shipped
# build; rav1e-asm.exe enables `asm`), at the owner's effort 10 (speed 0) and
# lower efforts, with 16 or more tiles; libaom 3.13.3 (ffmpeg 8.1.1)
# all-intra at several speeds.
set -u
E=$(dirname "$0")
B=D:/avif-bench
SRC="-f rawvideo -pix_fmt yuv444p10le -color_range pc -s 9504x6336 -i $B/src.yuv"
aom() { # <cpu-used> <crf> [extra aom-params]
    local label="aom-c$1-crf$2${3:+-$3}"
    label=${label//[=:]/-}
    bash "$E/run-arm.sh" "$label" ffmpeg -hide_banner -y $SRC -c:v libaom-av1 -usage allintra \
        -cpu-used "$1" -crf "$2" -row-mt 1 -tiles 4x4 -threads 32 -still-picture 1 \
        -color_primaries bt2020 -color_trc smpte2084 -colorspace bt2020nc -color_range pc \
        ${3:+-aom-params $3} -f obu "$B/$label.obu"
}
rav1e() { # <build> <speed> <q> <tiles> <threads>
    bash "$E/run-arm.sh" "$1-s$2-q$3-t$4-j$5" $B/rav1e-$1.exe $B/src.yuv 9504 6336 \
        "$B/$1-s$2-q$3-t$4-j$5.obu" "$2" "$3" "$4" "$5"
}
rav1e asm 0 1 16 16
rav1e asm 0 1 32 32
rav1e asm 0 1 64 32
rav1e asm 4 1 64 32
rav1e asm 6 1 64 32
aom 8 1
aom 6 1
aom 4 1
rav1e noasm 6 1 16 16
rav1e noasm 0 1 64 32
