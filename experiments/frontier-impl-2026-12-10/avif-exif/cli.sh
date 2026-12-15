#!/bin/bash
# Lane avif-exif: the same exports from a strehl command-line build, undated and without words, so two
# builds can be compared byte for byte.
#   cli.sh EXE MASTER OUTDIR [NAME=VALUE ...]
# Every STREHL_* variable is removed, then the NAME=VALUE pairs are set. One JSON report per file.
set -u
exe="$1"; master="$2"; out="$3"; shift 3
mkdir -p "$out"
for v in $(env | grep -o '^STREHL_[A-Z0-9_]*'); do unset "$v"; done
for kv in "$@"; do export "$kv"; done
run() {
  name="$1"; shift
  "$exe" develop "$master" --out "$out/$name" "$@" > "$out/$name.json" 2>&1
  echo "$name exit $?"
}
run sdr-srgb.avif --color-space srgb --quality 80 --speed 10
run sdr-p3.avif --color-space display-p3 --quality 80 --speed 10
run hdr-rec2020.avif --hdr --quality 80 --speed 10
run hdr-p3.avif --hdr --color-space display-p3 --quality 80 --speed 10
run gain-map.avif --gain-map --quality 80 --speed 10
run sdr.jpg --quality 90
run sdr.png
run p3.tiff --color-space display-p3
