. ./env.sh; S=/g/strehl-work/qf-pitdiscs/r2
until [ -e ../log/go4 ]; do sleep 5; done
O=$S/run/dragonfly/out; rm -f $S/store/dragonfly/planes.bin $O/w?.npy $O/e?.npy $O/g?.npy $O/pre-* $O/dead-*
export WIN=beetle NP=131; O=$S/run/beetle/out
python -c "
import replay as r; w=r.window(); r.first_pass(w)"
python light.py prep; python noise3r.py Y0 Q1; python noise3r.py Y3 Q3; python newway3.py Y0 Q1; python evaluate.py v-Q1n; python ring12.py v-Q1n; rm -f $O/w?.npy $O/e?.npy $O/g?.npy
export WIN=scarab NP=182; O=$S/run/scarab/out
python -c "
import replay as r; w=r.window(); r.first_pass(w)"
python light.py prep; python newway3.py Y0 Q1; python evaluate.py v-Q1n; python ring12.py v-Q1n; rm -f $O/w?.npy $O/e?.npy $O/g?.npy; echo finished
