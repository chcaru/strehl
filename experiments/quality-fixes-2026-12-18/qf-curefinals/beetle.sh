. /g/strehl-work/qf-curefinals/code/env.sh; export CURE=$1; set -e
[ -f data/beetle-$1/up.npy ] || python code/prep.py beetle $1; mkdir -p data/beetle-$1/out data/beetle-$1/look
for s in mask mask2 clean mend; do $g code/beetle/$s.py > log/beetle-$1-$s.log; tail -2 log/beetle-$1-$s.log; done
$g code/beetle/outline.py > log/beetle-$1-outline.log; tail -1 log/beetle-$1-outline.log
[ $1 = new ] && python code/ceiling.py beetle
$g code/beetle/grade.py deep data/beetle-$1/look/deep.tiff
