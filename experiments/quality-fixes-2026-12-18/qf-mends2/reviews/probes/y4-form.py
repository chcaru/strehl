"""A reference that the mend was not made of, asked for form and not for level: the agreement (correlation) of the fine drawing, all three colours, each less its blur of sigma 3, between a picture and the best shot that the mend did not use.
That shot went through the last row bare, so a rule on levels is not fair to it; this one is, as its controls tell. And the 14 patches that are farther than before, drawn."""
from base import *
C, T, S = (np.asarray(part(n), np.float32) / k for n, k in (('chosen', 257), ('trial', 257), ('shot', 1))); B = {n: np.load(O / f'bare-{n}.npy').astype(np.float32) / 257 for n in ('out', 'away3', 'away6', 'away12')}; who = np.load(O / 'who.npy'); mv = np.abs(C - T).max(-1) > 0; gx, gy = np.meshgrid(np.arange(WW), np.arange(HH)); M = [(who == q) & mv & (np.hypot(gx + X0 - p['x'], gy + Y0 - p['y']) <= p['r'] + 16) for q, p in enumerate(MENDS)]
hp = lambda v: v - cv2.GaussianBlur(v, (0, 0), 3); R0 = hp(B['out'])
def co(v): v = hp(v); return np.array([np.corrcoef(v[m].ravel(), R0[m].ravel())[0, 1] for m in M])
o = co(C)
for n, v in (('trial', T), ("the author's shot itself", S), ('trial blurred by 1 px', cv2.GaussianBlur(T, (0, 0), 1)), ('trial blurred by 2 px', cv2.GaussianBlur(T, (0, 0), 2)), ('chosen blurred by 1 px', cv2.GaussianBlur(C, (0, 0), 1)), ('chosen blurred by 2 px', cv2.GaussianBlur(C, (0, 0), 2)), ('half old in cells', np.where((((gx // 8) + (gy // 8)) % 2 == 0)[..., None], C, T)), ('trial moved by 1 px', np.roll(T, 1, 1)), ('3 away', B['away3']), ('6 away', B['away6']), ('12 away', B['away12'])):
    c = co(v); print(f'{n:28s} middle {np.median(c):.3f} against chosen {np.median(o):.3f} | better at {(c > o).sum()} of {len(c)}, by .02 and more {(c > o + .02).sum()}, worse by .02 and more {(c < o - .02).sum()}')
    if n == 'trial': k = np.argsort(c - o)[:6]; print('  the least:', [(int(MENDS[i]['x']), int(MENDS[i]['y']), round(float(o[i]), 2), round(float(c[i]), 2)) for i in k])
r = json.load(open(O / 'farther.json'))
sheet('farther', [tile([v[max(y - Y0 - 16, 0):y - Y0 + 17, x - X0 - 16:x - X0 + 17] for v in (S, C, T)], f'{x},{y}: {n} px, +{a:.1f}  shot|chosen|trial', 7) for a, n, x, y in r], 2)
