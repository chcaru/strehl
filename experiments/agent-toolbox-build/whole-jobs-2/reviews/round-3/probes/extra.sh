. /g/strehl-work/tb-review-wholejobs3/env.sh; cd $G/probes
for f in C:/strehl-scratch/impl/wt/tb-review-wholejobs3 G:/strehl-work/tb-review-wholejobs3/main3; do for k in 1 2; do echo "== $f $k"; FROM=$f python -u stream.py; done; done > $G/out/extra.txt 2>&1
