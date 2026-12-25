until grep -q "^finished" ../log/all4.txt; do sleep 5; done
. ./env.sh; python ref.py beetle:r4 scarab:r4 dragonfly:r4 > ../log/ref4.txt; cp ../run/scarab/out/v-Q3r4.npy ../run/scarab/out/v-first.npy
bash make-ref4.sh scarab 182 > ../log/makeref4.txt 2>&1
export WIN=scarab NP=182; python q3.py Q,bits=32; python end.py Q,bits=32 'B32:{}'
python -c "
import numpy as np, replay as r
a=np.load(r.G/'out/v-Q3r4.npy'); f=np.load(r.G/'out/v-first.npy'); print('one command against the first making, farthest',np.abs(a-f).max())
b=np.load(r.G/'out/v-B32.npy'); d=np.abs(a-b); t=np.load(r.G/'out/my-rule.npy'); mv=np.abs(a-t)>.5; print('32 against 64 bits: 99 %% %.4f, where it moves 99 %% %.4f, 1 in 100000 %.3f, farthest %.2f; px over 0.5 DN %d of %d'%(np.quantile(d,.99),np.quantile(d[mv],.99),np.quantile(d,.99999),d.max(),(d.max(-1)>.5).sum(),d.shape[0]*d.shape[1]))
"
bash lines4.sh scarab 182 v-Q3r4 v-B32; echo finished
