"""The hardest case, made: twelve hairs that cross a glint of the scarab at another depth, drawn as plant.py draws. python cross.py choose | tell <name>=<file on the window `cross`>:<the same form on the scarab> ...
By lot: glints of 60 to 300 px, over 15,000 DN, no other hair within 110 px. 3 or 5 px wide, 60 px long, 8, 16 or 30 planes nearer; six dark (120 DN, a shadow against the glint), six bright (3,000 DN, a lit hair, still darker than the glint).
Kept: over the hair's px that lie on the glint (its own plane over a third of its top) and, apart, on those beside it: the light with the hair less the light without it, over the same for the truth, which is the hair's light over the glint's own plane. 1 is all of it."""
import sys, json, numpy as np
from common import OUT, window
def choose():
    G = json.load(open(OUT / 'ref/scarab-glints.json')); T = {(o['x'], o['y']) for o in json.load(open(OUT / 'ref/thirteen.json'))}; rng = np.random.default_rng(20261227); P = []; WISH = [(w, n, l) for l in (120., 3000.) for n in (8, 16, 30) for w in (3, 5)]
    C = [g for g in G if 60 <= g['area'] <= 300 and g['top'] > 15000 and g['plane'] > 34 and 300 < g['i'] < 1704 and 300 < g['j'] < 1500]; rng.shuffle(C)
    for w, n, l in WISH: g = next(g for g in C if all(np.hypot(g['i'] - p['floor'][0], g['j'] - p['floor'][1]) > 110 for p in P)); P.append(dict(kind='cross', floor=[g['i'], g['j']], plane=g['plane'], nearer=n, wide=w, light=l, angle=float(rng.uniform(0, np.pi)), top=g['top']))
    json.dump(P, open(OUT / 'ref/cross.json', 'w'), indent=1); [print(p) for p in P]
def kept(a, b, P, own, Y=None):
    out = []; R = 40; yy, xx = np.mgrid[-R:R, -R:R]
    for p in P:
        i, j = p['floor']; s = np.s_[i - R:i + R, j - R:j + R]; u, c = yy * np.sin(p['angle']) + xx * np.cos(p['angle']), np.abs(-yy * np.cos(p['angle']) + xx * np.sin(p['angle'])); hair = (c < p['wide'] / 2 - .4) & (np.abs(u) < 26); o = own[p['plane']][s]; hot = o > o[R - 16:R + 16, R - 16:R + 16].max() / 3
        q = []
        for m in (hair & hot, hair & ~hot): d = p['light'] - o[m]; q.append(float(1 - np.abs(a[s][m] - p['light']).sum() / np.abs(o[m] - p['light']).sum()) if m.sum() > 5 else np.nan)
        out.append(q)
    return np.array(out)
def tell(files):
    P = json.load(open(OUT / 'ref/cross.json')); w = window('scarab'); own = {k: np.asarray(w.planes[k][..., 1]) for k in {p['plane'] for p in P}}; g = lambda f: np.load(f, mmap_mode='r')[..., 1]; t = None
    for n, f in {'today': OUT / 'cross/today.npy', **files}.items():
        k = kept(g(f), None, P, own); t = k if t is None else t; held = t[:, 0] >= .5
        print('%-10s on the glint %s' % (n, np.round(k[:, 0], 2)), '| held %d; least over today of those that today holds %.2f, under 0.9: %d' % ((k[:, 0] >= .5).sum(), (k[:, 0] / t[:, 0])[held].min() if held.any() else np.nan, ((k[:, 0] / t[:, 0])[held] < .9).sum()), '| mean %.2f' % np.nanmean(k[:, 0]), flush=True)
if __name__ == '__main__': choose() if sys.argv[1] == 'choose' else tell(dict(a.split('=') for a in sys.argv[2:]))
