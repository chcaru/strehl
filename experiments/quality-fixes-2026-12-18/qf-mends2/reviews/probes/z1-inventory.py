"""The green scarab's final: its 37 discs and 31 specks, each with the file from before it, whether a kept window holds it, and how far the two files part there. x, y are px of the upright merge.
Kinds: MEND (14, over a mend), GRID (14 discs + 31 specks, they undo a dimming by the no-grid change), BOTH (9, over the file with both changes; told apart later by which change made what they replaced)."""
import sys; sys.path[:0] = [r'C:\strehl-scratch\impl\root', 'C:/strehl-scratch/impl/wt/qf-mends2-near2/scripts']; import memguard; memguard.limit(2.5); sys.dont_write_bytecode = True
import json, pathlib, numpy as np, ast, subprocess
from bench import window
G = pathlib.Path('G:/strehl-work'); A = G / 'qf-mends'; O = G / 'qf-review-mends2/out/s'; Y = 181; X = 44; git = lambda p: subprocess.run(['git', '-C', str(pathlib.Path(__file__).parent), 'show', f'd4f992cdf:experiments/quality-fixes-2026-12-18/{p}'], capture_output=True, text=True, encoding='utf-8').stdout
ch = {}; exec(compile(git('qf-mends/choose.py'), 'choose', 'exec'), ch); SP = next(ast.literal_eval(n.value) for n in ast.parse(git('qf-stripes/candidate.py')).body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'SPECKS')
D = [dict(kind='MEND', x=x, y=y, r=r, own=(x, y, r) in ch['OWN']) for v in ch['HOLD'].values() for x, y, r in v] + [dict(kind='MEND', x=ch['LAST'][0], y=ch['LAST'][1], r=ch['LAST'][2], own=False, last=True)] + [dict(kind='GRID', x=q[0], y=q[1], r=q[2]) for q in ch['GIVE_WAY']] + [dict(kind='SPECK', x=q[0] - X, y=q[1] + Y, r=q[2]) for q in SP] + [dict(kind='BOTH', x=q[0], y=q[1], r=q[2], tooth=q in ch['TOOTH']) for q in ch['AGAIN'] + ch['TOOTH']]
W = {'one': 'scarab', 'two': '300be2a2eb35247acef07706', 'three': '0d51e8906c6fe35784abf9c0'}; box = {}
for n, f in W.items(): w = window(G / 'tb3-window/store3' / f).wide; box[n] = (*w.where(0, 0), w.shape[1], w.shape[0], len(w.numbers))
print(box); npy = lambda n: np.load(A / f'{n}.npy', mmap_mode='r'); st = 'G:/strehl-work/qf-stripes/final/green-scarab-a2-no-grid-CANDIDATE-before-specks'
F = {n: npy(p) for n, p in dict(final='out/finished-both-3', both2='out/finished-both-2', both='out/finished-both', nogrid='out/finished-nogrid', newer='out/finished-newer', first='round-1/finished-candidate', cand2='out/finished-candidate', third='out/finished-candidate-3').items()} | {f'sp{k}': np.load(O / f'sp{k}.npy', mmap_mode='r') for k, e in ((1, ''), (2, '-2'), (3, '-3'))}
t = np.load(O / 'placed.npy', mmap_mode='r'); print('the placed final against finished-both-3: px that differ', sum(int((t[i:i + 512] != F['final'][i:i + 512]).any(-1).sum()) for i in range(0, 9143, 512)))
for d in D:
    h = d['r'] + 4; s = np.s_[d['y'] - Y - h:d['y'] - Y + h + 1, d['x'] - h:d['x'] + h + 1]; i, j = np.mgrid[-h:h + 1, -h:h + 1]; m = np.hypot(i, j) <= d['r']; p = {n: np.float32(v[s]) / 257 for n, v in F.items()}; e = {n: round(float(np.sqrt(((v - p['final'])[m] ** 2).mean())), 1) for n, v in p.items()}
    d['off'] = e; d['win'] = [n for n, (a, b, u, v, _) in box.items() if a + h <= d['x'] < a + u - h and b + h <= d['y'] < b + v - h]; d['edge'] = int(max([min(d['x'] - a, a + u - d['x'], d['y'] - b, b + v - d['y']) for n, (a, b, u, v, _) in box.items() if n in d['win']], default=0))
    print(d['kind'], d['x'], d['y'], d['r'], d['win'], d['edge'], {k: v for k, v in d.items() if k in ('own', 'last', 'tooth') and v}, e)
json.dump(D, open(O / 'discs.json', 'w')); from collections import Counter; print(Counter((d['kind'], bool(d['win'])) for d in D))
