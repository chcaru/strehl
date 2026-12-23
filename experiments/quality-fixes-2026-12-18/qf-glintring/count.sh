#!/usr/bin/env bash
# Squares (filled.py, glints of the layer-off picture) and outlines (detect.py) of every arm of a subject.   count.sh <subject> <arm> [<arm> ...]
cd "$(dirname "$0")" || exit 1
s=$1; shift
o=G:/strehl-work/qf-glintring/counts; mkdir -p $o
at() { python -I -c "import json,sys; print(json.load(open('G:/strehl-work/qf-glintring/scan/$s.json'))['arms'][sys.argv[1]])" "$1"; }
l=(); for a in "$@"; do l+=("$a=$(at "$a")"); done
python filled.py "$o/$s-squares.json" "$(at off)" "${l[@]}"
for a in "$@"; do python detect.py count "$o/$s-$a.json" "$(at "$a")" | head -1; done
