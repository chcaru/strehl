#!/bin/sh
# Second batch, base member 1 only: capture 3 (the axial-colour reference) and two focus positions.
cd "$(dirname "$0")"
O=C:/strehl-scratch/impl/qh-raw/out
D=D:/StrehlCaptures
until grep -q "=== all done" C:/strehl-scratch/impl/qh-raw/scan-all.log; do sleep 15; done
run() { name=$1; shift; echo "=== $name $(date +%H:%M:%S)"; python stackscan.py "$@" "$O/$name" 2>&1 | tail -3; }
run c3-11226 $D/stack-1794786793543-11226
run s8651a $D/stack-1795460665629-8651
run s8651b $D/stack-1795476520452-8651
echo "=== more done $(date +%H:%M:%S)"
