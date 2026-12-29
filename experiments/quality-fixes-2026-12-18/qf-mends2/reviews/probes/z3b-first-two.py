"""Two specks were held back before any file was written that lacks them (3905,5502 and 4198,4231). What they replaced is made here: the one-exposure merge's light laid under the disc, over the merge without the grid, through the same last row."""
import sys; sys.path[:0] = [r'C:\strehl-scratch\impl\root', 'C:/strehl-scratch/impl/wt/qf-mends2-near2/scripts']; import memguard; memguard.limit(2.5); sys.dont_write_bytecode = True
import json, pathlib, numpy as np
from bench import stack, through
G = pathlib.Path('G:/strehl-work'); O = G / 'qf-review-mends2/out/s'; D = json.load(open(O / 'discs2.json')); Y = 181; H = 34; i, j = np.mgrid[-H:H + 1, -H:H + 1]; ON = sys.argv[1]; import bench.photograph as ph
said = json.loads((G / 'qf-scarabglints/final/answers.json').read_text('utf-8')); S = stack(str(G / 'qf-scarabglints/mixed-final/master.tiff'))
try: t = through('green-scarab-a2', on=S)
except Exception: t = through('green-scarab-a2', on=S, **said)
g, o = (np.rot90(ph.opened(p), 1) for p in (G / 'finals-2026-12-27/green-scarab-CANDIDATE-no-grid/merge/master.tiff', pathlib.Path(ON))); parts = []; some = [q for q, d in enumerate(D) if (d['x'], d['y']) in ((3905, 5502), (4198, 4231))]
for q in some: d = D[q]; s = np.s_[d['y'] - H:d['y'] + H + 1, d['x'] - H:d['x'] + H + 1]; a, b = np.array(g[s], np.float32), np.array(o[s], np.float32); k = np.clip(d['r'] + 1.5 - np.hypot(i, j), 0, 1)[..., None].astype(np.float32); parts.append((d['y'] - H, d['x'] - H, a + k * (b - a), np.ones(k.shape[:2], np.float32)))
c, _ = t.run(parts)
for q in some: d = D[q]; np.save(O / f'own-{q}.npy', np.array(c[d['y'] - Y - H:d['y'] - Y + H + 1, d['x'] - H:d['x'] + H + 1])); print(d['x'], d['y'], 'made')
