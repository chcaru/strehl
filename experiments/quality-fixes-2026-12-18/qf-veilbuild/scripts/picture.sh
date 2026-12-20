#!/usr/bin/env bash
# qf-veilbuild: every read of one published picture's pair. Usage: picture.sh <P tag, e.g. Pgs> [today tag]
# today defaults to <P>-today (the GPU fold, switch unset); the arm is <P>-veil (CPU fold, seam on).
set -u
S=/c/strehl-scratch/impl/qf-veilseam
P=$1
TT=${2:-$P-today}
T=$S/work/$TT/master.tiff
A=$S/work/$P-veil/master.tiff
D=$S/work/$P-veil/veil
O=$S/tables/pic-$P
cd $S/scripts || exit 2
W=$(python -I -c "import tifffile,sys;print(tifffile.memmap(sys.argv[1],mode='r').shape[1])" $A)
{
  echo "== $P: today $TT, arm $P-veil"
  grep -h "veil seam" $S/work/$P-veil/stack.log | head -1 | cut -c1-300
  echo "== plan"; python -I plan_where.py $D $W
  echo "== support (bit for bit outside the plan's support)"; python -I support.py $T $A $D 3
  python -I support_out.py $T $A $D 3 512
  echo "== far differences (over 64 px from the support; the restoration's frame-wide filter, not the plan)"
  python -I far_abs.py $T $A $D 64
  echo "== audit"; python -I audit.py $T $A $O-audit > $O-audit.txt 2>&1; echo "audit exit $?"; head -14 $O-audit.txt
  echo "== noise split"; python -I split_noise.py $O-audit-tiles.npz $D 1.5 | head -20
  echo "== seam signature"; python -I seam_detect.py $T $A $D 2>/dev/null
} > $O.txt 2>&1
echo "$P done: $O.txt"
