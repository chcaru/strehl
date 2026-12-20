#!/usr/bin/env bash
# qf-chroma: the owner's pairs from the HDR exports at the owner's settings (today | guided), native crops of
# 256 px with a 3 x copy, the file's own PQ codes scaled to 8 bit for both panels; then the Web emulation's
# view of the same places (Web scale 2546 / 9504).
set -u
X=C:/strehl-scratch/impl/qf-chroma/x
O=/c/strehl-scratch/impl/wt/qf-chroma/experiments/quality-fixes-2026-12-18/qf-chroma/owner-pairs
cd /c/strehl-scratch/impl/wt/qf-chroma/experiments/quality-fixes-2026-12-18/qf-chroma/scripts || exit 2
pair() {  # name subject x y size
  python pairs.py --out "$O" --name "$1" --win "$3,$4,$5" --file "today=$X/$2-default-HDR.avif" --file "guided=$X/$2-guided-HDR.avif"
}
web() {
  python pairs.py --out "$O/web" --name "$1" --win "$3,$4,$5" --scale 0.267887 --file "today=$X/$2-default-Web.png" --file "guided=$X/$2-guided-Web.png"
}
for spec in "gain-1-moth-glint-field moth 6150 1880 256" "gain-2-moth-green-vein moth 5000 2300 256" \
            "gain-3-weevil-scale-edges weevil 6450 2050 256" \
            "cost-1-moth-hair moth 4600 4600 256" "cost-2-moth-speckle moth 1792 768 256" \
            "cost-3-weevil-speckle weevil 6400 3328 256"; do
  set -- $spec
  pair "$@"
  web "$@"
done
