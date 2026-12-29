"""Every kept plane round every judgeable disc (69 x 69 px, camera light), read once; and how sharp each plane is there: the green less its blur of sigma 1.5, squared, over the disc and 3 px more, and over a wider ring."""
import sys; sys.path[:0] = [r'C:\strehl-scratch\impl\root', 'C:/strehl-scratch/impl/wt/qf-mends2-near2/scripts']; import memguard; memguard.limit(2.5); sys.dont_write_bytecode = True
import json, pathlib, numpy as np, cv2
from bench import window
G = pathlib.Path('G:/strehl-work'); O = G / 'qf-review-mends2/out/s'; D = json.load(open(O / 'discs.json')); W = {'one': 'scarab', 'two': '300be2a2eb35247acef07706', 'three': '0d51e8906c6fe35784abf9c0'}; H = 34; i, j = np.mgrid[-H:H + 1, -H:H + 1]; rr = np.hypot(i, j)
for n, f in W.items():
    w = window(G / 'tb3-window/store3' / f).wide; a, b = w.where(0, 0); mine = [(q, d) for q, d in enumerate(D) if d['win'] and max(d['win'], key=lambda m: d['edge'] if m == n else -1) == n and d['win'][-1] == n and not (O / f'pl-{q}.npy').exists()]
    if not mine: continue
    out = {q: np.zeros((len(w.numbers), 2 * H + 1, 2 * H + 1, 3), np.float32) for q, _ in mine}
    for k in range(len(w.numbers)):
        v = w.planes[k]; v = np.asarray(v)
        for q, d in mine:
            y, x = np.clip(np.arange(d['y'] - b - H, d['y'] - b + H + 1), 0, v.shape[0] - 1), np.clip(np.arange(d['x'] - a - H, d['x'] - a + H + 1), 0, v.shape[1] - 1); out[q][k] = v[np.ix_(y, x)]
    for q, d in mine: np.save(O / f'pl-{q}.npy', out[q]); json.dump(list(map(int, w.numbers)), open(O / f'num-{n}.json', 'w'))
    print(n, 'read', len(mine), flush=True)
for q, d in enumerate(D):
    if (O / f'pl-{q}.npy').exists():
        p = np.load(O / f'pl-{q}.npy'); num = json.load(open(O / f"num-{d['win'][-1]}.json")); e = []
        for v in p: g = v[..., 1]; g = (g - cv2.GaussianBlur(g, (0, 0), 1.5)) ** 2; e.append((g[rr <= d['r'] + 3].mean() ** .5, g[rr <= d['r'] + 14].mean() ** .5))
        e = np.array(e); near, wide = e.argmax(0); d['best'] = num[int(near)]; d['wide'] = num[int(wide)]; o = np.argsort(-e[:, 0])[:6]; d['tops'] = [num[int(t)] for t in o]; print(q, d['kind'], d['x'], d['y'], 'sharpest at the disc', d['best'], [(num[int(t)], round(float(e[t, 0]), 1)) for t in o], 'wider', d['wide'])
json.dump(D, open(O / 'discs2.json', 'w'))
