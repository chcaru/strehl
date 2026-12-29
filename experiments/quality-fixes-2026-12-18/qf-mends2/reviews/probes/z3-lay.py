"""The shots at the discs taken through the scarab's own finish (its last row, bare: without the glint layer and the restoration, which ask for a program). Three shots each: the sharpest at the disc (a), the next sharpest (b),
the sharpest over a ring 14 px wider (c). Squares of 69 px; those that touch one another go into separate pictures. And, for the four discs that no file ever stood without, the author's kept mended light laid in under the disc. Usage: z3-lay.py: goes on where it stood."""
import sys; sys.path[:0] = [r'C:\strehl-scratch\impl\root', 'C:/strehl-scratch/impl/wt/qf-mends2-near2/scripts']; import memguard; memguard.limit(2.5); sys.dont_write_bytecode = True
import json, pathlib, numpy as np, cv2, os
from bench import stack, through, window
G = pathlib.Path('G:/strehl-work'); A = G / 'qf-mends/out'; O = G / 'qf-review-mends2/out/s'; D = json.load(open(O / 'discs2.json')); W = {'one': 'scarab', 'two': '300be2a2eb35247acef07706', 'three': '0d51e8906c6fe35784abf9c0'}; Y = 181; H = 34; i, j = np.mgrid[-H:H + 1, -H:H + 1]
said = json.loads((G / 'qf-scarabglints/final/answers.json').read_text('utf-8')); S = stack(str(G / 'qf-scarabglints/mixed-final/master.tiff'))
try: t = through('green-scarab-a2', on=S, **said)
except Exception as e:
    print('asked first:', type(e).__name__)
    try: t = through('green-scarab-a2', on=S)
    except Exception as e2: print(type(e2).__name__, str(e2)[:150]); t = through('green-scarab-a2', on=S, **said)
print('gives the newer final', t.same, t.corner, flush=True); n = np.load(A / 'finished-newer.npy', mmap_mode='r'); print('px off the newer final', sum(int((np.asarray(t.codes[k:k + 512]) != n[k:k + 512]).any(-1).sum()) for k in range(0, len(n), 512)), flush=True)
M = {k: t._matrix(window(G / 'tb3-window/store3' / f)) for k, f in W.items()}; can = [q for q, d in enumerate(D) if (O / f'pl-{q}.npy').exists()]; turn = {}
for q in can: turn[q] = next(k for k in range(9) if all(turn[p] != k or max(abs(D[p]['x'] - D[q]['x']), abs(D[p]['y'] - D[q]['y'])) > 2 * H + 50 for p in turn))
print('turns', max(turn.values()) + 1, flush=True)
for ref in 'abc':
    if all((O / f'sh-{ref}-{q}.npy').exists() for q in can): continue
    for k in range(max(turn.values()) + 1):
        some = [q for q in can if turn[q] == k]; parts = []
        for q in some:
            d = D[q]; num = json.load(open(O / f"num-{d['win'][-1]}.json")); p = {'a': d['tops'][0], 'b': d['tops'][1], 'c': d['wide']}[ref]; parts.append((d['y'] - H, d['x'] - H, (np.load(O / f'pl-{q}.npy', mmap_mode='r')[num.index(p)] @ M[d['win'][-1]]).astype(np.float32), np.ones((2 * H + 1,) * 2, np.float32)))
        c, _ = t.run(parts)
        for q in some: d = D[q]; np.save(O / f'sh-{ref}-{q}.npy', np.array(c[d['y'] - Y - H:d['y'] - Y + H + 1, d['x'] - H:d['x'] + H + 1]))
        print(ref, k, len(some), flush=True)
own = [q for q in can if D[q].get('own')]; parts = []
for q in own:
    d = D[q]; z = np.load(A / f"light-{d['win'][-1]}.npz"); x0, y0 = z['at']; s = np.s_[d['y'] - y0 - H:d['y'] - y0 + H + 1, d['x'] - x0 - H:d['x'] - x0 + H + 1]; m = np.where(np.hypot(i, j) <= d['r'] + 2, 1, z['laid'][s]).astype(np.float32); parts.append((d['y'] - H, d['x'] - H, np.array(z['light'][s], np.float32), m)); print('own', d['x'], d['y'], 'mask in the disc before', round(float(z['laid'][s][np.hypot(i, j) <= d['r'] - 1].mean()), 2))
c, _ = t.run(parts)
for q in own: d = D[q]; np.save(O / f'own-{q}.npy', np.array(c[d['y'] - Y - H:d['y'] - Y + H + 1, d['x'] - H:d['x'] + H + 1]))
print('done')
