. /g/strehl-work/qf-curefinals/code/env.sh; export CURE=$1; set -e
[ -f data/scarab-$1/up.npy ] || python code/prep.py scarab $1; rm -f data/scarab-$1/*-matte.npy data/scarab-$1/alpha-rim.npy data/scarab-$1/wide-90.npy
for s in matte rim; do $g code/scarab/$s.py; done; $g code/scarab/make.py wide; $g code/scarab/hairs.py; $g code/scarab/dust.py find fill; [ $1 = new ] && python code/ceiling.py scarab; $g code/scarab/make.py A2
