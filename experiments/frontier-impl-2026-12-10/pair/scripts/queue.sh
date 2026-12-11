#!/bin/sh
# Lane pair: every render, one after another through the GPU queue (render.py takes a ticket per render).
E=C:/strehl-scratch/impl/wt/pair/target/release/strehl.exe
RIG=C:/strehl-scratch/impl/rig/caps
B1=$RIG/stack-1796946742382-8919
B2=$RIG/stack-1796947486220-8919
B3=$RIG/stack-1796950545381-8919
B4=$RIG/stack-1796951535639-8919
B5=$RIG/stack-1796952361956-8919
B6=$RIG/stack-1796952647213-8919
B7=$RIG/stack-1796952883206-8919
S=C:/strehl-scratch/impl/pair/scripts
r() { tag=$1; shift; cap=$1; shift; python $S/render.py "$tag" "$E" "$cap" "$@"; }
for s in "$@"; do
  case $s in
    def) r B5 $B5; r B6 $B6; r B7 $B7; r B2 $B2; r B1 $B1 ;;
    m1) for b in B5 B6 B7 B2 B1; do eval c=\$$b; r $b-m1 $c STREHL_PIXEL_SHIFT=member1; done ;;
    nr) for b in B5 B6 B7 B2 B1; do eval c=\$$b; r $b-nr $c STREHL_OPTICAL_RESTORE=off; done ;;
    step) r B3 $B3; r B4 $B4 ;;
    exact) for b in B5 B6 B7 B2 B1; do eval c=\$$b; r $b-ex $c STREHL_PIXEL_SHIFT_ASSEMBLY=exact; done ;;
    cpu) r B7-cpu $B7 STREHL_GPU_FOLD=off ;;
  esac
done
echo queue-done "$@"
