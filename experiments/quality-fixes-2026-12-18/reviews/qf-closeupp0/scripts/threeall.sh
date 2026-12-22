# the blind places at three sizes; run from the folder above
S=C:/strehl-scratch/impl/qf-review-closeupp0; R=C:/strehl-scratch/impl/wt/qf-closeupp0/experiments/quality-fixes-2026-12-18/qf-closeupp0/tables
for m in web half native; do python -I scripts/three.py $m crops/blind tables/blind-places.txt "published, cropped to this frame=D:/edited/macro/insects/glitter-weevil-result-HDR (4).avif@$R/reg-survey-published.json" "single test shots (141 planes)=$S/runs/svpf/own.avif" "four-shot night 11 (64 planes, a slice)=$S/runs/n11/own.avif@$R/reg-survey-night11.json"; done
