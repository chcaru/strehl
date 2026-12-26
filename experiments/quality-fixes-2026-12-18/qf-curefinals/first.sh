. /g/strehl-work/qf-curefinals/code/env.sh; export CURE=$1; set -e; A=data/beetle-$1; B=data/beetle-first-$1; mkdir -p $B
[ -f $A/up.npy ] || python code/prep.py beetle $1; $g code/beetle/mask.py; $g code/beetle/mask2.py
ln -f $A/up.npy $B/up.npy; cp $A/quarter.npy $A/mask4.npy $B/
for s in clean mend; do $g code/beetle-first/$s.py > log/first-$1-$s.log; done; $g code/beetle-first/grade.py deep $B/deep.tiff; python code/unlike.py $1; rm -f $B/clean*.npy $B/up.npy $B/cut*.npy
