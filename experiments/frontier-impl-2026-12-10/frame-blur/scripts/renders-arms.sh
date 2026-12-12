#!/bin/sh
# Lane frame-blur: the picture arms. Each arm's input is a folder of hard links to the capture's archives with the
# listed members or planes left out (prep_drop.py); rendered under the default, no switch, master kept.
set -u
S=/c/strehl-scratch/impl/wt/frame-blur/experiments/frontier-impl-2026-12-10/frame-blur/scripts
EXE=C:/strehl-scratch/impl/frame-blur/bin/strehl.exe
C=C:/strehl-scratch/impl/rig/caps
A=C:/strehl-scratch/impl/frame-blur/arms
IN=C:/strehl-scratch/impl/frame-blur/in
one() {
  # one <tag> <capture> <arm>
  python "$S/prep_drop.py" "$2" "$IN/$1-$3" "$A/$1-$3.json" || return 1
  python "$S/render.py" "arm-$1-$3" "$EXE" "$IN/$1-$3" KEEP_MASTER=1
}
for arm in $*; do
  t=${arm%%-*}; a=${arm#*-}
  case $t in
    n1) c=$C/night3/stack-1797077710177-12054 ;;
    n2) c=$C/night3/stack-1797078314399-12054 ;;
    n3) c=$C/night3/stack-1797078967033-12054 ;;
    n4) c=$C/night3/stack-1797079348439-12054 ;;
    furn) c=$C/day2/stack-1797021674712-643 ;;
  esac
  one "$t" "$c" "$a"
done
echo renders-arms done
