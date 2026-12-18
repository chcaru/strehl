#!/bin/sh
# Scan the owner's ladder stacks one after another (one Python process at a time).
cd "$(dirname "$0")"
O=C:/strehl-scratch/impl/qh-raw/out
D=D:/StrehlCaptures
run() { name=$1; shift; echo "=== $name $(date +%H:%M:%S)"; python stackscan.py "$@" "$O/$name" 2>&1 | tail -4; }
run s2293 $D/stack-1796648455445-2293 --hl --members-every 10
run f8919 C:/strehl-scratch/frontier/caps/stack-1796903300319-8919 --hl --members-every 5
run s0650 $D/stack-1796516720085-650 --hl --members-every 10
run s2555 $D/stack-1796555766941-2293 --hl --members-every 10
run s23913 $D/stack-1796268703331-23913 --hl --members-every 15
run s23060 $D/stack-1795947971615-23060 --hl --members-every 20
run s14989 $D/stack-1795860804269-14989 --hl --members-every 20
run s6379 $D/stack-1796817766087-6379 --hl --members-every 1
run s8919iso800 $D/stack-1796854665711-8919 --hl --members-every 1
run s6379iso100 $D/stack-1796815577662-6379 --hl --members-every 3
echo "=== all done $(date +%H:%M:%S)"
