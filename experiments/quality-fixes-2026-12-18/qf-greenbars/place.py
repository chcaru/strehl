"""place.py CUT.npz MAP.txt GROUPS.json MOVEMENT.json : round two, line 2 (what is left of the movement at the place, its floor by planting), and three asks made AFTER the lines were read."""
import json, sys
import numpy as np
from scipy.ndimage import shift as sf
from scipy.stats import mannwhitneyu, spearmanr
import four
sys.argv, A = [sys.argv[0]] + sys.argv[1:4] + ['NUL'], sys.argv
M = np.float32([[2.87, -.34, -.17], [-.26, 1.89, -.24], [-.8, -1.28, 3.86]]); z = np.load(A[1]); S, num = z['S'], [int(v) for v in z['numbers']]; K = json.load(open(A[1].replace('.npz', '.json'))); P, nb = K['places'], K['bars']; at, (res, G) = four.placed(A[2]), four.record(A[3]); mv = json.load(open(A[4])); E = mv['bars'] + mv['like']; MID = 16
src = lambda n, k: four.source(at[num[n]], k['x'], k['y']); med = np.median
print('LINE 2. the record: stated floor of a shot\'s place, middle', np.round(med([m['sigma'] for q in G for m in q['members'] if m['sigma']], 0), 4), 'px; spread over ten places of the frame, middle', np.round(med([m['spread'] for q in G for m in q['members'] if m['spread']], 0), 4), 'highest 5 %', np.round(np.percentile([m['spread'] for q in G for m in q['members'] if m['spread']], 95, 0), 3))
hp = lambda a: (lambda b: (2 * b[:, 1:-1] - b[:, :-2] - b[:, 2:]) / 4)((2 * a[1:-1] - a[:-2] - a[2:]) / 4)
def left(n, m, plant=(0, 0)):
    p = S[n, m]; sp = four.spline(p); k = P[m]; c = src(n, k); o = np.zeros((4, 2)); U = [four.put(sp, o, c, False, 8, None, (v, -v))[..., 1] for v in (np.array([.5, 0]), np.array([0, .5]), np.zeros(2))]; D = np.stack([hp(U[0] - U[2]).ravel(), hp(U[1] - U[2]).ravel()], 1)
    y = p[MID - 8:MID + 9, MID - 8:MID + 9, 1].astype(float)
    if any(plant): v = np.array(plant) / 2; y = y + four.put(sp, o, c, False, 8, None, (v, -v))[..., 1] - U[2]
    y = hp(y).ravel(); w = 1 / np.sqrt(np.maximum(p[MID - 7:MID + 8, MID - 7:MID + 8, 1].ravel(), 30.)); D = D * w[:, None]; y = y * w; C = np.linalg.pinv(D.T @ D); b = C @ D.T @ y; e = np.sqrt(np.diag(C) * ((y - D @ b) ** 2).sum() / (len(y) - 2)); return b, e
Q = [(m, num.index(e['plane'])) for m, e in enumerate(E) if m >= nb or e['has']]; R = [left(n, m) for m, n in Q]; b, e = np.array([r[0] for r in R]), np.array([r[1] for r in R]); bar = np.array([m < nb for m, _ in Q]); ok = e.max(1) < .15
print('at the place, green of odd against even px: own error under .15 px at', int(ok.sum()), 'of', len(ok), '(bars', int((ok & bar).sum()), ')'); mag = np.hypot(*b.T)
print('left there, middle: bars %.3f, like lights %.3f px; p %.2f; highest at bars %.2f' % (med(mag[ok & bar]), med(mag[ok & ~bar]), mannwhitneyu(mag[ok & bar], mag[ok & ~bar])[1], mag[ok & bar].max()), '; own error middle %.3f' % med(e[ok]))
I = [q for q, t in zip(Q, ok) if t and q[0] >= nb]; b0 = b[ok & ~bar]
for d in (.05, .1, .25, .5):
    g = np.array([left(n, m, (d, 0))[0] for m, n in I]); print(f'planted {d}: found {med(g[:, 0] - b0[:, 0]):.3f}; laid on the place\'s own {med(g[:, 0]):.3f}, over the highest 5 % of the unplanted ({np.percentile(np.hypot(*b0.T), 95):.2f}) at {np.mean(np.hypot(*g.T) > np.percentile(np.hypot(*b0.T), 95)):.0%}')
print('\nd. exactly: p', [round(float(mannwhitneyu([x[k] for x in mv['bars'] if x['has']], [x[k] for x in mv['like']], alternative='greater')[1]), 4) for k in ('moved', 'across')])
print('\nAFTER THE LINES. 1. the third question with its control: a shift of blue, bars gone | new bars at the like lights')
def q(c, i, j): v = np.maximum(c[i, j] @ M, 1); return v[1] / max(v[2], 20)
def has(c, way, i=MID, j=MID): a = q(c, i, j); n = (q(c, i, j - 1), q(c, i, j + 1)) if way == 'upright' else (q(c, i - 1, j), q(c, i + 1, j)); return a / max(*n, .02) >= 1.1 and a > 1
anyb = lambda c: any(has(c, w, MID + a, MID + d) for w in ('upright', 'level') for a in range(-3, 4) for d in range(-3, 4)); clean = [(m, n) for m, n in Q if m >= nb and not anyb(S[n, m])]
for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (.5, 0), (-.5, 0), (0, .5), (0, -.5), (.25, 0), (-.25, 0), (0, .25), (0, -.25)):
    def mvd(n, m): p = S[n, m].astype(float).copy(); p[..., 2] = sf(p[..., 2], (dy, dx), order=3, mode='nearest'); return p
    print(f'   x {dx:5} y {dy:5}: {sum(not has(mvd(n, m), P[m]["way"]) for m, n in Q if m < nb)} of {bar.sum()} gone | any bar within 3 px of the old one {sum(anyb(mvd(n, m)) for m, n in Q if m < nb)} | new at {sum(anyb(mvd(n, m)) for m, n in clean)} of {len(clean)}')
print('\n2. focus of blue and of green, from the 33 px round it WITHOUT the inner 9 (the bar is not in it)')
def en(a): d = np.zeros(a.shape[:-2]); mask = np.ones((32, 32), bool); mask[11:21, 11:21] = False; x = np.diff(a, axis=-1)[..., :-1, :] ** 2 + np.diff(a, axis=-2)[..., :, :-1] ** 2; return (x * mask).sum((-1, -2))
Eg, Eb = en(S[..., 1].astype(np.float64)), en(S[..., 2].astype(np.float64)); 
def top(e): sm = np.array([np.convolve(e[:, m], np.ones(3) / 3, 'same') for m in range(e.shape[1])]); return sm.argmax(1)
tg, tb = top(Eg), top(Eb); lag = tb - tg; print('   blue\'s sharpest plane less green\'s, middle: bars', med(lag[:nb]), 'like lights', med(lag[nb:]), '; quarter and three quarters over all', np.percentile(lag, [25, 75]))
dist = np.array([n - tg[m] for m, n in Q]); print('   the plane used less green\'s sharpest there: bars', np.percentile(dist[bar], [25, 50, 75]), 'like lights', np.percentile(dist[~bar], [25, 50, 75]))
fo, me = [], []; rng = range(-6, 7); prof = {o: [] for o in rng}
for m, n in Q:
    if m >= nb: continue
    x, y = [], []
    for o in rng:
        t = n + o
        if not 0 <= t < len(num): continue
        c = S[t, m]; a = q(c, MID, MID); f = (q(c, MID, MID - 1), q(c, MID, MID + 1)) if P[m]['way'] == 'upright' else (q(c, MID - 1, MID), q(c, MID + 1, MID)); v = np.log(max(a, .02) / max(*f, .02)); prof[o].append(v); x.append(np.log(Eg[t, m] / Eb[t, m])); y.append(v)
    fo += list(np.array(x) - np.mean(x)); me += list(np.array(y) - np.mean(y))
print('   ln s by planes from the bar\'s own, middle of the bars:', {o: round(float(med(v)), 2) for o, v in prof.items()}, '\n   from plane to plane, green sharper than blue against s: rank %.2f (p %.3f)' % tuple(spearmanr(fo, me)))
