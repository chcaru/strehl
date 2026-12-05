#!/bin/sh
# GH1 (shift fallback) and GT1 (ground key + body placement) on the scarab, in-focus map.
cd /c/dev/blog/death-of-software/projects/strehl
cargo build --release --locked -p strehl-cli > /c/strehl-scratch/ga-impl/build-ghgt.log 2>&1; echo "build exit $?"
grep -c "Compiling strehl-cli" /c/strehl-scratch/ga-impl/build-ghgt.log
cp target/release/strehl.exe /c/strehl-scratch/ga-impl/strehl-cli.exe
cd /c/strehl-scratch/ga-impl
python bench.py gh1 STREHL_ALIGN_TILES=infocus STREHL_HIGHLIGHT_SHIFT=fallback --keep
python bench.py gt1 STREHL_ALIGN_TILES=infocus STREHL_HIGHLIGHT_SHIFT=fallback STREHL_TONE_GROUND=key STREHL_TONE_BODY=on --keep
for t in ga2 gh1 gt1; do echo "== $t"; grep -E "^highlights      : [0-9]|fused|refused|STREHL_HIGHLIGHT_SHIFT=fallback\)$|tone ground key|tone body|tone ground  |usable tiles|in-focus tiles of" out/$t/log.txt | grep -v "structure .* shift" | head -12; echo "fallback lines: $(grep -c 'STREHL_HIGHLIGHT_SHIFT=fallback)' out/$t/log.txt)"; done
