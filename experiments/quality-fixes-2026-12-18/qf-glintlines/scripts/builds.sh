#!/bin/bash
# one hold of the builders' lock: tests and program, the base program, clippy
L=/c/strehl-scratch/impl/locks/build.lock
for i in $(seq 1 24000); do [ -e /c/strehl-scratch/impl/locks/quiet.flag ] || { mkdir $L 2>/dev/null && break; }; sleep .5; [ $i = 24000 ] && { echo "lock held: $(cat $L/owner.txt)"; exit 91; }; done
trap 'rm -rf $L' EXIT; echo "qf-glintlines builds.sh pid $$ $(date '+%F %T')" > $L/owner.txt
S=G:/strehl-work/qf-glintlines; T=/g/strehl-work/qf-glintring/target; export LOCALAPPDATA=$S/local TEMP=$S/tmp TMP=$S/tmp CARGO_INCREMENTAL=0 CARGO_TARGET_DIR=G:/strehl-work/qf-glintring/target STREHL_CAPTURES=$S/none STREHL_FOURSHOT_CAPTURES=$S/none PATH="/c/Users/chris/AppData/Local/bin/NASM:$PATH"
room() { free=$(powershell -NoProfile -Command '[int]((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1MB)' | tr -d '\r'); echo "commit free $free GB $(date +%T)"; [ "$free" -ge 18 ]; }
W=/c/strehl-scratch/impl/wt/qf-glintlines; cd $W; git log -1 --format=%h; git status --short | wc -l
room || exit 92; cargo test --release --locked --jobs 4 -p strehl-cli --no-run --lib --test pits-whole > $S/log/t2.txt 2>&1; r=$?; echo "tests $r"; [ $r = 0 ] || exit $r
cp $T/release/strehl.exe $S/bin/strehl.exe; grep -o 'Executable.*' $S/log/t2.txt
room || exit 92; cargo clippy --release --locked --jobs 4 -p strehl-cli -p strehl-gpu --all-targets --no-deps -- -D warnings > $S/log/clippy.txt 2>&1; echo "clippy $?"
cd $S/base; room || exit 92; cargo build --release --locked --jobs 4 -p strehl-cli --bin strehl > $S/log/base.txt 2>&1; r=$?; echo "base $r"; [ $r = 0 ] && cp $T/release/strehl.exe $S/bin/base.exe
sha256sum $S/bin/*.exe
