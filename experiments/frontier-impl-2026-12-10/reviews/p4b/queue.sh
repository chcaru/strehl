#!/bin/sh
# Review of p4b bar 6: the reviewer's renders, one after another through the GPU queue (render.py takes a ticket).
E=C:/strehl-scratch/impl/wt/p4b/target/release/strehl.exe
RIG=C:/strehl-scratch/impl/rig/caps
FR=C:/strehl-scratch/frontier/caps
D=$RIG/stack-1796949550043-8919
B5=$RIG/stack-1796952361956-8919
B6=$RIG/stack-1796952647213-8919
DENSE=$FR/stack-1796900092655-8919
PROD=$FR/stack-1796903300319-8919
cd C:/strehl-scratch/impl/p4b-review2
r() { tag=$1; shift; cap=$1; shift; P4B_CACHE=$tag P4B_KEEP=$KEEP python render.py "$tag" "$E" "$cap" "$@"; }
KEEP=1
r D-off $D
r D-exact $D STREHL_PIXEL_SHIFT_ASSEMBLY=exact
r B5-off $B5
r B5-exact $B5 STREHL_PIXEL_SHIFT_ASSEMBLY=exact
r B6-off $B6
r B6-exact $B6 STREHL_PIXEL_SHIFT_ASSEMBLY=exact
r D-nr-off $D STREHL_OPTICAL_RESTORE=off
r D-nr-exact $D STREHL_PIXEL_SHIFT_ASSEMBLY=exact STREHL_OPTICAL_RESTORE=off
r B5-nr-off $B5 STREHL_OPTICAL_RESTORE=off
r B5-nr-exact $B5 STREHL_PIXEL_SHIFT_ASSEMBLY=exact STREHL_OPTICAL_RESTORE=off
r B6-nr-off $B6 STREHL_OPTICAL_RESTORE=off
r B6-nr-exact $B6 STREHL_PIXEL_SHIFT_ASSEMBLY=exact STREHL_OPTICAL_RESTORE=off
r dense1-off $DENSE
r dense1-exact $DENSE STREHL_PIXEL_SHIFT_ASSEMBLY=exact
KEEP=0
r D-exact-cpu $D STREHL_PIXEL_SHIFT_ASSEMBLY=exact STREHL_GPU_FOLD=off
r prod-off-gpu $PROD
r prod-off-cpu $PROD STREHL_GPU_FOLD=off
echo queue-done
