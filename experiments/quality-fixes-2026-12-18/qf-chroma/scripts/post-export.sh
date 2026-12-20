#!/usr/bin/env bash
# qf-chroma: after batch 3, the Web emulation of each HDR export (the hunt's web.py: Mitchell to 2546 px and the
# preset's output sharpening; no AV1 step), the line-4 zero check in the exports and whole-file code differences.
set -u
X=C:/strehl-scratch/impl/qf-chroma/x
S=/c/strehl-scratch/impl/wt/qf-chroma/experiments/quality-fixes-2026-12-18
W=$S/../quality-hunt-2026-12-18/qh-atlas/scripts/web.py
cd "$S/qf-chroma/scripts" || exit 2
for f in moth-default moth-guided moth-guided-dark weevil-default weevil-guided; do
  [ -e "$X/$f-Web.png" ] || python -I "$W" "$X/$f-HDR.avif" "$X/$f-Web.png"
done
for s in moth weevil; do
  echo "== $s guided: zeros, HDR"; python pairs.py --zeros "$X/$s-default-HDR.avif" "$X/$s-guided-HDR.avif"
  echo "== $s guided: code differences, HDR"; python pairs.py --diff "$X/$s-default-HDR.avif" "$X/$s-guided-HDR.avif"
  echo "== $s guided: code differences, Web"; python pairs.py --diff "$X/$s-default-Web.png" "$X/$s-guided-Web.png"
done
echo "== moth guided-dark: zeros, HDR"; python pairs.py --zeros "$X/moth-default-HDR.avif" "$X/moth-guided-dark-HDR.avif"
echo "== moth guided-dark: code differences, HDR"; python pairs.py --diff "$X/moth-default-HDR.avif" "$X/moth-guided-dark-HDR.avif"
