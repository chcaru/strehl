import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import json
import numpy as np
f = json.load(open('G:/strehl-work/qf-n7/local/depths.json'))
eye = dict(blocks=144, ribs=142, streak=61, spot=128, thread=124)
print({k: v for k, v in f['blocks'].items() if k != 'has'})
for t, e in eye.items():
    print('==', t, 'eye', e)
    for b, h in f[t]['has'].items():
        h = np.array(h); m = np.array([np.median(h[max(k-1,0):k+2]) for k in range(len(h))])
        n0 = 0
        r = m / np.median(m)
        # peaks: local tops of the run, over 1.5, 12 planes apart
        tops, q = [], r.copy()
        while q.max() >= 1.5 and len(tops) < 5:
            k = int(q.argmax()); tops.append((k, round(float(r[k]), 1))); q[max(k-12, 0):k+13] = 0
        print(f'{b:12s}', 'voice', f[t][b][:3], 'tops (index)', tops, 'at the eye', round(float(r[max(0, e-4):e+5].max()), 1), 'least', round(float(r.min()), 2))
