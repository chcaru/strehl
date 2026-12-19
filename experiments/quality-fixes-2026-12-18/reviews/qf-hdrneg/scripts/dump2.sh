#!/bin/bash
# usage: dump.sh <name> <master> <recipe>
S=/c/strehl-scratch/impl/qf-review-hdrneg
name=$1
if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then echo "quiet flag"; exit 3; fi
mkdir -p $S/dump
export QRV_MASTER="$2" QRV_RECIPE="$3" QRV_OUT="C:/strehl-scratch/impl/qf-review-hdrneg/dump/$name"
cd $S/out
$S/bin/head-tests2.exe qrv_dump --ignored --nocapture --test-threads=1 > $S/logs/dump-$name.log 2>&1
e=$?
echo "exit $e" >> $S/logs/dump-$name.log
echo "$name exit $e"
