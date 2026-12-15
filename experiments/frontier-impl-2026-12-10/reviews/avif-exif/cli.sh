#!/bin/bash
# Review of lane avif-exif: the same command-line exports from one build, into OUTDIR.
#   cli.sh EXE MASTER OUTDIR [NAME=VALUE ...]
# Every STREHL_* variable is removed first, then NAME=VALUE pairs are set. STREHL_GAIN_MAP=on is always
# set so the gain-map file can be made. One JSON report per file; one line per run with its exit code.
set -u
exe="$1"; master="$2"; out="$3"; shift 3
mkdir "$out" || exit 2
for v in $(env | grep -o '^STREHL_[A-Z0-9_]*'); do unset "$v"; done
export STREHL_GAIN_MAP=on
for kv in "$@"; do export "$kv"; done
run() {
  name="$1"; shift
  "$exe" develop "$master" --out "$out/$name" "$@" > "$out/$name.json" 2>&1
  echo "$name exit $?"
}
run sdr-srgb.avif --color-space srgb --quality 70 --speed 10
run sdr-p3.avif --color-space display-p3 --quality 70 --speed 10
run sdr-rec2020.avif --color-space rec2020 --quality 70 --speed 10
run hdr-rec2020.avif --hdr --quality 70 --speed 10
run hdr-p3.avif --hdr --color-space display-p3 --quality 70 --speed 10
run hdr-srgb.avif --hdr --color-space srgb --quality 70 --speed 10
run gain-map.avif --gain-map --quality 70 --speed 10
run sdr.jpg --quality 90
run sdr.png
run p3.tiff --color-space display-p3
