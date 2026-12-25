export PLANES=mended; . ./env.sh; O=/g/strehl-work/qf-glintshape; FORM="T4(G,least=2,far=1,reach=16,a=.1,broad=1.2,inplane=(.1,.3),rival=(1.5,2.5))"
while ! grep -q "all told" $O/log/c12.txt; do sleep 5; done
python sharp13.py; python prep.py scarab | tail -1; mkdir -p $O/mended/scarab/pair
python pair.py read scarab cure "P@0=$FORM" "F1=U(G)"; python pair.py make scarab "p4=order='cure'" "P=form='P'" "Fo=form='P',order='form'"
python after.py scarab today:lowpass:4:T p4:layer:8:R P:lowpass:4:PL
echo "=== against the mended planes"; bash judged2.sh scarab T R P PL p4; bash tell.sh scarab T R P PL p4 | grep -v "^(\|new:\|carried" | cut -c1-330; python linei.py scarab p4 P 2>/dev/null | grep "window\|3950\|4500" | cut -c1-420
unset PLANES; echo "=== against the kept planes"
F=""; for n in T R P PL p4; do F="$F $n=G:/strehl-work/qf-glintshape/mended/scarab/v-$n.npy"; done; F="kept=G:/strehl-work/qf-glintshape/scarab/today.npy today=G:/strehl-work/qf-glintshape/mended/scarab/today.npy $F"
export PYTHONPATH="$PYTHONPATH;G:\\strehl-work\\qf-glintshape\\rev"; cd $O/rev; python judge.py scarab $F | grep -v largest | cut -c1-420; python tiles.py scarab $F | cut -c1-330; echo all told
