"""Dimmed lights colour by colour, by own code: chosen file against trial. A light: the highest of 3 x 3 px of my own kernel's answer (middle 1.3 px less a ring 2.8 to 5.6), 6 steps of 255 or more.
It fell when nothing within 1 px holds four fifths. Told of each: the shot's height there, and the light's own level (not over a ring) before, after, in the shot. Control: 30 tops wiped in one colour.
Also the author's own measure on the same files, and lights by the level alone."""
from base import *
from collections import Counter
C, T, S = (np.asarray(part(n), np.float32) / k for n, k in (('chosen', 257), ('trial', 257), ('shot', 1))); FL = 6.; rng = np.random.default_rng(5); moved = np.abs(C - T).max(-1) > 0; disc = np.zeros(moved.shape, bool); who = np.load(O / 'who.npy'); ii, jj = np.ogrid[:HH, :WW]
for d in DISCS: disc |= np.hypot(ii + Y0 - d['y'], jj + X0 - d['x']) <= d['r'] + 3
def fell(a, b, c, on=None):
    p, q = ff(a[..., c]), mx(ff(b[..., c])); return p, q, (p == mx(p)) & (p >= FL) & (q < .8 * p) & (moved if on is None else on)
rows = []; hS = [mx(ff(S[..., c])) for c in range(3)]; lS = [mx(cv2.blur(S[..., c], (3, 3))) for c in range(3)]
for c in range(3):
    p, q, m = fell(C, T, c); a, b = cv2.blur(C[..., c], (3, 3)), mx(cv2.blur(T[..., c], (3, 3))); n = int(((p == mx(p)) & (p >= FL) & moved).sum()); i, j = np.nonzero(m); s = hS[c][i, j]
    print('red green blue'.split()[c], 'lights in changed px', n, 'fell', len(i), '| the shot has four fifths', int((s >= .8 * p[i, j]).sum()), 'and the light itself fell by a fifth too', int(((s >= .8 * p[i, j]) & (b[i, j] < .8 * a[i, j])).sum()), '| over 15 steps: fell', int((p[i, j] > 15).sum()), 'and the shot has it', int(((p[i, j] > 15) & (s >= .8 * p[i, j])).sum()))
    rows += [dict(x=int(X0 + v), y=int(Y0 + u), c=c, h=round(float(p[u, v]), 1), now=round(float(q[u, v]), 1), shot=round(float(hS[c][u, v]), 1), lv=round(float(a[u, v]), 1), lv_now=round(float(b[u, v]), 1), lv_shot=round(float(lS[c][u, v]), 1), disc=bool(disc[u, v]), who=int(who[u, v])) for u, v in zip(i, j)]
real = sorted([r for r in rows if r['shot'] >= .8 * r['h']], key=lambda r: r['now'] - r['h']); print('all fell', len(rows), 'real', len(real), 'near a disc', sum(r['disc'] for r in real), 'heights', Counter(int(min(r['h'], 40) // 4 * 4) for r in real)); [print(r) for r in real[:24]]
W2 = T.copy(); tops = []; 
for c in range(3):
    p = ff(T[..., c]); u = np.argwhere((p == mx(p)) & (p > 10) & (ff(C[..., c]) > 8) & (mx(ff(C[..., c])) < 1.15 * p) & moved & (np.minimum(ii, HH - ii) > 20) & (np.minimum(jj, WW - jj) > 20)); k = 0
    for i, j in rng.permutation(u):
        if all(abs(i - a) + abs(j - b) > 30 for a, b, _ in tops): z = W2[i - 3:i + 4, j - 3:j + 4, c]; z[...] = np.minimum(z, np.percentile(T[i - 6:i + 7, j - 6:j + 7, c], 20)); tops.append((i, j, c)); k += 1
        if k == 10: break
hit = 0
for c in range(3): _, _, m = fell(C, W2, c); m = mx(np.uint8(m), 5) > 0; hit += sum(m[i, j] for i, j, k in tops if k == c)
print('control, wiped in one colour:', len(tops), 'named', hit)
import sys; sys.stdout.flush(); json.dump(rows, open(O / 'fell.json', 'w'))
e, f = (np.float32(cv2.blur(v, (11, 11)) * 121 - cv2.blur(v, (5, 5)) * 25) / 96 for v in (C, T)); hc, ht, hs = mx(C) - e, mx(T) - f, mx(S) - np.float32(cv2.blur(S, (11, 11)) * 121 - cv2.blur(S, (5, 5)) * 25) / 96
m = (C == mx(C, 7)) & (hc > 8) & (ht < .8 * hc) & moved[..., None]; print("the author's measure: fell", int(m.sum()), 'and the shot has it', int((m & (hs >= .8 * hc)).sum()), '| shot at .6 to .8', int((m & (hs >= .6 * hc) & (hs < .8 * hc)).sum()))
