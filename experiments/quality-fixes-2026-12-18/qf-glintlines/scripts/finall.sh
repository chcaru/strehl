cd /g/strehl-work/qf-glintlines; for s in dragonfly scarab beetle; do python -B fin.py $s "$@" || exit 1; done
