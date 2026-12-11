#!/bin/bash
set -e
d=/tmp/strehl-lane-linux/target-aarch64/aarch64-unknown-linux-gnu/debug
out=/mnt/c/strehl-scratch/impl/linux/pi-bin
t=$(grep -o '/tmp/[^)]*strehl_capture-[0-9a-f]*' "$1" | tail -1)
cp "$t" "$d/examples/hold-fixture" "$out/"
sha256sum "$out"/*
