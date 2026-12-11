#!/bin/sh
E=C:/strehl-scratch/impl/wt/p4b/target/release/strehl.exe
cd C:/strehl-scratch/impl/p4b-review3
r() { tag=$1; shift; cap=$1; shift; P4B_CACHE=$tag P4B_KEEP=0 python render.py "$tag" "$E" "$cap" "$@"; }
r B6-exact C:/strehl-scratch/impl/rig/caps/stack-1796952647213-8919 STREHL_PIXEL_SHIFT_ASSEMBLY=exact
r D-exact C:/strehl-scratch/impl/rig/caps/stack-1796949550043-8919 STREHL_PIXEL_SHIFT_ASSEMBLY=exact
r prod-off-gpu C:/strehl-scratch/frontier/caps/stack-1796903300319-8919
r prod-off-cpu C:/strehl-scratch/frontier/caps/stack-1796903300319-8919 STREHL_GPU_FOLD=off
echo queue-done
