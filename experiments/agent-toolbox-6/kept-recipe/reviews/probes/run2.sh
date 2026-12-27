cd /g/strehl-work/tb-review-kept-recipe/probe
LIMIT=srgb=3fc173fe; export LIMIT
sed '/^if \[ -n/,$d' engine.sh > engine-fn.sh
set -- given; . ./engine-fn.sh
for k in split2 split3; do alone $k cure.tiff "$k\\settings.json" --layers "$W\\$k\\data"; done
alone on-another-merge on.tiff "kept\\settings.json" --layers "$W\\kept\\data"
alone at-another-place elsewhere.tiff "kept\\settings.json" --layers "$W\\kept\\data"
cp cure.tiff recorded.tiff; cp /g/strehl-work/qf-scarabglints/mixed-TRIAL-3/master.tiff.made.toml recorded.tiff.made.toml
alone recorded recorded.tiff "kept\\settings.json" --layers "$W\\kept\\data"
