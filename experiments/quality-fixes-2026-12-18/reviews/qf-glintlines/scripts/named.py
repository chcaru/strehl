"""Point C: lines H, H2 and G at the places named before, by my own measure: share of the layer-off picture's fine structure and of the sharpest shot's, within 7 px of the place; light (green, median of 7 x 7) beside it.
Point B: every spot where the guard brings light back (from harms2.py), against the shot that is sharpest there: whose light is nearer to the shot, the picture without the guard or with it?"""
from w import *; from shots import choose, crops; from harms2 import rt, hp as hp2
NAMED = dict(dragonfly=[('H hair', 1820, 5552), ('H ridge', 3155, 4707), ('H2 lost glint', 3274, 3108), ('H2 fold', 2794, 3190), ('H2 haze', 2836, 2718)], scarab=[('H2 lost glint', 4869, 4976), ('G', 3960, 4561), ('G', 4137, 4517), ('G', 3889, 5698), ('G', 4143, 4786), ('G', 4240, 4515), ('G', 4266, 4286), ('G', 4263, 5029), ('G', 4100, 4904), ('G', 4595, 4212), ('G', 3835, 5157)], beetle=[('H line', 5294, 3247)])
sp = json.loads((G/'cols/spots.json').read_text()); fine = lambda v: hp2(rt(v)); OUT = {}
for n in ('dragonfly', 'scarab', 'beetle'):
    o = G/'cols'/n; X, Y = corner(WIN[n]); A = {q.stem: np.load(q) for q in sorted(o.glob('*.npy')) if q.stem != 'most'}; H, W = A['today'].shape[:2]; P = [(t, x, y) for t, x, y in NAMED[n]]
    for base in ('today', 'ring-8'): P += [(f'BACK {base}', x+X, y+Y) for x, y, c in sp[f'{n}|{base}|light']]
    P = [q for q in P if 41 <= q[1]-X < W-41 and 41 <= q[2]-Y < H-41]; ks, _ = choose(n, [(x, y) for _, x, y in P], A['layer-off']); C = crops(n, {k: [(x, y) for (_, x, y), kk in zip(P, ks) if kk[0] == k] for k in {kk[0] for kk in ks}}); worse = []
    for (t, x, y), kk in zip(P, ks):
        if (kk[0], x, y) not in C: continue
        s = C[kk[0], x, y]; c = np.s_[y-Y-40:y-Y+40, x-X-40:x-X+40]; m = np.s_[33:48, 33:48]; sh = lambda u, r: float((u*r).sum()/(r*r).sum()); fs, fo = fine(s)[m], fine(A['layer-off'][c])[m]
        if t[:4] != 'BACK': print(f'{n:9s} {t:14s} {x},{y} shot {kk[0]:3d} | of layer off:', *(f'{b} {sh(fine(v[c])[m], fo):.2f}' for b, v in A.items() if b != 'layer-off'), '| of the sharp shot:', *(f'{b} {sh(fine(v[c])[m], fs):.2f}' for b, v in A.items()), flush=True); continue
        base = t[5:]; w_, g_, l_ = A[base][c], A[base+'+guard'][c], A['layer-off'][c]; ch = (rt(g_)-rt(w_)) > .02; ch &= np.hypot(*np.mgrid[-40:40, -40:40]) < 16
        if ch.sum() < 10: continue
        lum = lambda v: float(rt(v)[ch].mean()); d = {b: lum(v)-lum(s) for b, v in (('without', w_), ('with', g_), ('off', l_))}; worse.append((abs(d['with'])-abs(d['without']), base, x, y, kk[0], int(ch.sum()), d))
    for base in ('today', 'ring-8'):
        L = [q for q in worse if q[1] == base]; bad = sorted([q for q in L if q[0] > .01], reverse=True); good = [q for q in L if q[0] < -.01]; print(f'{n} {base}: spots where the guard brings light back {len(L)}; nearer to the sharpest shot with the guard {len(good)}, nearer without {len(bad)}, alike {len(L)-len(good)-len(bad)}'); [print('    worse', x, y, 'shot', k, 'px', c, 'root of light over the shot:', {b: round(v, 3) for b, v in d.items()}) for _, _, x, y, k, c, d in bad[:12]]
    OUT[n] = [(q[0], q[1], q[2], q[3], q[4], q[5]) for q in sorted(worse, reverse=True)]
    (G/'cols/worse.json').write_text(json.dumps(OUT))
