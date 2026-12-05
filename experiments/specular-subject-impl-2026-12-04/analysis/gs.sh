#!/bin/sh
# GS2: the surface prior against the election, both on the CPU fold, in-focus map; scarab and wing.
cd /c/dev/blog/death-of-software/projects/strehl
cargo build --release --locked -p strehl-cli > /c/strehl-scratch/ga-impl/build-gs2.log 2>&1; echo "build exit $?"
grep -c "Compiling strehl-cli" /c/strehl-scratch/ga-impl/build-gs2.log
cp target/release/strehl.exe /c/strehl-scratch/ga-impl/strehl-cli.exe
cd /c/strehl-scratch/ga-impl
python bench.py gs-base STREHL_ALIGN_TILES=infocus STREHL_GPU_FOLD=off
python bench.py gs-prior STREHL_ALIGN_TILES=infocus STREHL_GPU_FOLD=off STREHL_FUSION=prior
W=D:/StrehlCaptures/stack-1795860804269-14989
BENCH_RUN=$W python bench.py wing-gs-base STREHL_ALIGN_TILES=infocus STREHL_GPU_FOLD=off
BENCH_RUN=$W python bench.py wing-gs-prior STREHL_ALIGN_TILES=infocus STREHL_GPU_FOLD=off STREHL_FUSION=prior
for t in gs-base gs-prior wing-gs-base wing-gs-prior; do echo "== $t"; grep -E "^fusion|prior width|transfer width|^gpu fold|GPU fold|usable|in-focus tiles of|^total" out/$t/log.txt | cut -c1-300 | head -8; done
