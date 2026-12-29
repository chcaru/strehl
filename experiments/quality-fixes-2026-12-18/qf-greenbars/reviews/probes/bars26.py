"""The 26 bars of the window by my own way to the sensor; how many lights the 346 px are; level bars by the kind of row."""
from base import *
import json
from scipy.ndimage import label
from scipy.stats import binom
z = np.load('G:/strehl-work/qf-greenbars/out/cut.npz'); S = z['S']; C = json.load(open('G:/strehl-work/qf-greenbars/out/cut.json')); num = [int(v) for v in z['numbers']]; P = C['places']; nb = C['bars']
def q(c): v = np.maximum(c @ M, 1); return v[..., 1] / np.maximum(v[..., 2], 20)
print('bar | plane | s | sensor row of its blue | that row modulo 6 | filled | rows to the nearest filled px row | planes that hold it: on filled rows / all'); tot = {}
for m, k in enumerate(P[:nb]):
    a = q(S[:, m]); A = a[:, 16, 16]; f = np.maximum(a[:, 16, 15], a[:, 16, 17]) if k['way'] == 'upright' else np.maximum(a[:, 15, 16], a[:, 17, 16]); s = A / np.maximum(f, .02); has = (s >= 1.1) & (A > 1); g = S[:, m, 14:19, 14:19, 1]; sh = np.sqrt((np.diff(g, axis=1) ** 2).sum((1, 2)) + (np.diff(g, axis=2) ** 2).sum((1, 2))); o = [n for n in np.argsort(-sh)[:5] if has[n]]
    if not o: print(k['x'], k['y'], k['way'], 'no sharp plane has it'); continue
    row = np.array([sensor(n, True)[0][k['x'] - X0] for n in num]); kd = kind(row); n = o[0]; r = np.rint(row[n]); d = min(min(abs(r - v), abs(r - v - 1)) for v in FILLED); sharp = has & (sh > .5 * sh.max()); t = tot.setdefault(k['way'], [0, 0, 0]); t[kd[n]] += 1
    print(k['x'], k['y'], k['way'], num[n], '%.2f' % s[n], '%.2f' % row[n], int(feeds(row[n:n + 1])[0] % 6), kd[n] == 0, int(d), f'{int((sharp & (kd == 0)).sum())}/{int(sharp.sum())}')
print(tot, '; 17 or more of 20 by lot at .165: p %.1e' % binom.sf(16, 20, .165), '; at .5 (if only this rest of six could hold a bar): p %.4f' % binom.sf(16, 20, .5))
like = [kind(sensor(num[int(np.argmax([np.abs(np.diff(S[n, m, 14:19, 14:19, 1], axis=0)).sum() for n in range(len(num))]))], True)[0][P[m]['x'] - X0:][:1])[0] for m in range(nb, len(P))]; print('like lights by kind', np.bincount(like, minlength=3).tolist())
L = np.zeros((3, 2)); seen = {}; per = []
for n in range(0, len(NUM), 2):
    v = np.maximum(plane(n) @ M, 1); b = v[..., 2]; Q = v[..., 1] / np.maximum(b, 20); row = sensor(NUM[n], True)[0]; near = abs(row - np.rint(row)) < .25; k = kind(row)
    lit = np.zeros(b.shape, bool); lit[1:-1] = np.minimum(b[:-2], b[2:]) > 1000; lev = lit.copy(); f = np.ones(b.shape); f[1:-1] = np.maximum(Q[:-2], Q[2:]); lev &= (Q > 1) & (f < 1) & (Q / np.maximum(f, .02) >= 1.5)
    for e in range(3): L[e] += [lit[:, near & (k == e)].sum(), lev[:, near & (k == e)].sum()]
    u = np.zeros(b.shape, bool); f = np.maximum(Q[:, :-2], Q[:, 2:]); u[:, 1:-1] = (np.minimum(b[:, :-2], b[:, 2:]) > 1000) & (Q[:, 1:-1] > 1) & (f < 1) & (Q[:, 1:-1] / np.maximum(f, .02) >= 1.5); u &= (near & (k == 0))[None]; I, J = np.nonzero(u); per += [(i, j, n) for i, j in zip(I, J)]
print('level bars of half, in a million lights: filled, same rest, others', np.round(1e6 * L[:, 1] / L[:, 0], 1).tolist(), L[:, 1].tolist()); m = np.zeros((HI, WI), bool)
for i, j, _ in per: m[i, j] = True
lb, c = label(np.pad(m, 3)[3:-3, 3:-3], np.ones((3, 3))); from scipy.ndimage import binary_dilation; lb, c2 = label(binary_dilation(m, np.ones((5, 5)))); print('the px on filled rows', len(per), 'lie at', int(m.sum()), 'px of the picture, in', c2, 'separate lights')
