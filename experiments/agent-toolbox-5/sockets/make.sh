#!/bin/bash
# make.sh <file.rs> <out folder> : one patch, one source, both forms: a module and a library.
# STD: the unpacked rust-std component for wasm32-unknown-unknown (`rustup target add` gives the same).
export TEMP=${TEMP:-.} ; f=$1; o=$2; n=$(basename "$f" .rs); mkdir -p "$o"
LLD="$(rustc +1.98.0 --print sysroot)/lib/rustlib/x86_64-pc-windows-msvc/bin/rust-lld.exe"
t() { s=$(date +%s%N); "$@"; r=$?; echo "$(basename $1) $r $(( ($(date +%s%N)-s)/1000000 )) ms"; }
C="--edition 2024 -C opt-level=3 -C panic=abort -C codegen-units=1 --crate-type cdylib"
t rustc +1.98.0 $C --target wasm32-unknown-unknown --sysroot "$STD" -C linker="$LLD" -C target-feature=+simd128 -C strip=symbols -o "$o/$n.wasm" "$f"
t rustc +1.98.0 $C -C strip=symbols -o "$o/$n.dll" "$f"
ls -la "$o/$n".{wasm,dll}
