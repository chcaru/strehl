#!/bin/sh
# GR2 (capped restoration tiles) alone, then everything built that passed: in-focus map, GH1, GR2, GT1 (+ Q47 body).
cd /c/dev/blog/death-of-software/projects/strehl
cargo build --release --locked -p strehl-cli > /c/strehl-scratch/ga-impl/build-gr2.log 2>&1; echo "build exit $?"
grep -c "Compiling strehl-cli" /c/strehl-scratch/ga-impl/build-gr2.log
cp target/release/strehl.exe /c/strehl-scratch/ga-impl/strehl-cli.exe
cd /c/strehl-scratch/ga-impl
python bench.py gr2 STREHL_ALIGN_TILES=infocus STREHL_RESTORE_TILES=capped
python bench.py all STREHL_ALIGN_TILES=infocus STREHL_HIGHLIGHT_SHIFT=fallback STREHL_RESTORE_TILES=capped STREHL_TONE_GROUND=key STREHL_TONE_BODY=on --keep
W=D:/StrehlCaptures/stack-1795860804269-14989
BENCH_RUN=$W python bench.py wing-gr2 STREHL_ALIGN_TILES=infocus STREHL_RESTORE_TILES=capped
for t in ga2 gr2 all wing-ga wing-gr2; do echo "== $t"; grep -E "tiles with glints kept|in-focus tiles of 256|^                  [RGB]: cutoff|cutoffs R/G/B|tone ground key|^detail" out/$t/log.txt | cut -c1-330 | head -9; done
