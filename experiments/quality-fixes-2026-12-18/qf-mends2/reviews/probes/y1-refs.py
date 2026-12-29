"""The judge with other references and planted mends. No program: the last row of the finish over bare light (without the glint layer and the restoration), the same for every side.
Per place of the 106: the author's shot; OUT = the sharpest plane that the mend did not use, within 6 of its sharp one, by own measure (green less its blur of sigma 2, squared, over the place).
Planted mends: the light of single planes 3, 6 and 12 away. The faults planted into the trial file are in y2-judge.py. The author's folded light is gone from the folder, so the trial is taken as finished.
Usage: y1-refs.py N: makes up to N of the pictures that are not there yet."""
import sys; N = int(sys.argv[1])
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-mends2-near2/scripts'); sys.dont_write_bytecode = True
from base import *
import time
from bench import stack, through, window
w = window('G:/strehl-work/tb3-window/store3/beetle').wide; (x, y, a, b), (W, H) = w._rect, w._size; off = 256; l, t, r, d = off * bool(x), off * bool(y), off * (x + a < W), off * (y + b < H); w._place = [x + l, y + t, a - l - r, b - t - d]
assert tuple(w.where(0, 0)) == (X0, Y0) and w.shape == (HH, WW)
base = np.array(w.whole, np.float32); who = np.load(O / 'who.npy'); num = list(w.numbers); print('numbers', num[0], num[-1], flush=True)
f = O / 'own-planes.json'
if not f.exists():
    e, ask = {}, {}
    for q, p in enumerate(MENDS):
        for k in range(max(num.index(p['shot']) - 6, 0), min(num.index(p['shot']) + 7, len(num))): ask.setdefault(k, []).append(q)
    for k in sorted(ask):
        v = np.array(w.planes[k], np.float32)[..., 1]; v = (v - cv2.GaussianBlur(v, (0, 0), 2)) ** 2
        for q in ask[k]: p = MENDS[q]; i, j, r = int(p['y'] - Y0), int(p['x'] - X0), int(p['r']); e.setdefault(q, {})[num[k]] = float(v[i - r:i + r + 1, j - r:j + r + 1].mean() ** .5)
        print(k, end=' ', flush=True)
    out = {q: dict(best=max(v, key=v.get), out=max((k for k in v if k not in MENDS[q]['planes']), key=v.get), share=round(max(v[k] for k in v if k not in MENDS[q]['planes']) / max(v.values()), 2)) for q, v in e.items()}; json.dump(out, open(f, 'w'))
own = {int(k): v for k, v in json.load(open(f)).items()}; print('own best plane is in the mend at', sum(v['best'] in MENDS[q]['planes'] for q, v in own.items()), 'of 106; the best outside has of its sharpness, middle', np.median([v['share'] for v in own.values()]), 'least', min(v['share'] for v in own.values()), flush=True)
def of_planes(pick):
    L, by = base.copy(), {}
    for q in range(len(MENDS)): by.setdefault(pick(q), []).append(q)
    for p, some in by.items(): z = np.isin(who, some); L[z] = w.planes[num.index(p)][z]
    return L
def away(n): return lambda q: num[(lambda k: k + n if k + n < len(num) else k - n)(num.index(MENDS[q]['shot']))]
MAKE = {'shot': lambda: of_planes(lambda q: MENDS[q]['shot']), 'out': lambda: of_planes(lambda q: own[q]['out']), 'away3': lambda: of_planes(away(3)), 'away6': lambda: of_planes(away(6)), 'away12': lambda: of_planes(away(12))}
todo = [n for n in MAKE if not (O / f'bare-{n}.npy').exists()][:N]
if todo: S = stack('G:/strehl-work/qf-pitcard/whole/beetle-unset/master.tiff'); t = through('black-jewel-beetle-b-deep', on=S); print('the finish gives the chosen file', t.same, flush=True)
for n in todo:
    t1 = t.lay((w, np.float32(MAKE[n]()), np.float32(who >= 0)), bare=True); np.save(O / f'bare-{n}.npy', np.asarray(t1.codes[Y0:Y0 + HH, X0:X0 + WW])); print(n, 'made', flush=True)
