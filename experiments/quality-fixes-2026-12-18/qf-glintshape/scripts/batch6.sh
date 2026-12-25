. ./env.sh; O=/g/strehl-work/qf-glintshape; while ! grep -q "4500,4720" $O/log/b5.txt; do sleep 3; done
export PYTHONPATH="$(cygpath -w $O/r4);$PYTHONPATH"
for w in scarab beetle; do WIN=$w python $O/r4/thin.py; rm -f $O/r4/out/$w-ridge*.npy; done
python thinkept.py scarab u2 m1
