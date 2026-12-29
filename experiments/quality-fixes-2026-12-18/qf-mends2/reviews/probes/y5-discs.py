"""The 81 discs, from the author's sheet discs.png (every fourth px of a tile is a px: shot, chosen, mend without the disc, mend with it): in each disc (r + 3), is the mend nearer the shot without the disc or with it?
Told apart by whether the light itself got darker by over a fifth without the disc. And specks: spots of one px that the trial has over the chosen file AND over the shot, in one colour."""
from base import *
D = cv2.imread(str(A / 'discs.png'))[..., ::-1].astype(np.float32); n = 33; tw, th = 4 * (n * 4 + 2), n * 4 + 14; gy, gx = np.mgrid[-16:17, -16:17]; rows = []; bad = []; full = {k: np.asarray(part(k), np.float32) / 257 for k in ('chosen', 'trial')}; print(D.shape, tw * 3, th * 27)
for q, d in enumerate(DISCS):
    t = D[q // 3 * th:(q // 3 + 1) * th, q % 3 * tw:(q % 3 + 1) * tw]; s, c, no, yes = (t[14:144:4, k * (n * 4 + 2) + 2:k * (n * 4 + 2) + 133:4] for k in range(4)); m = np.hypot(gx, gy) <= d['r'] + 3; k = 'red green blue'.split().index(d['colour']); e = lambda v: float(np.sqrt(((v - s)[m] ** 2).mean())); pk = lambda v: float(mx(cv2.blur(v[..., k], (3, 3)))[16, 16])
    i, j = d['y'] - Y0, d['x'] - X0; bad.append(max(float(np.abs(full[a][i - 16:i + 17, j - 16:j + 17] - b).max()) for a, b in (('chosen', c), ('trial', yes)) if min(i, j) > 16))
    rows.append(dict(x=d['x'], y=d['y'], r=d['r'], no=round(e(no), 1), yes=round(e(yes), 1), old=round(e(c), 1), lv=round(pk(c)), lv_no=round(pk(no)), lv_shot=round(pk(s))))
print('the tiles against the files, most steps off', max(bad)); own = [r for r in rows if r['lv_no'] < .8 * r['lv']]; own9 = [r for r in rows if r['lv_no'] < .9 * r['lv']]
for w, g in (('all', rows), ('light itself down by a fifth', own), ('light itself down by a tenth', own9), ('light itself not down by a fifth', [r for r in rows if r not in own])): print(w, len(g), 'nearer without the disc', sum(r['no'] < .9 * r['yes'] for r in g), 'with it', sum(r['yes'] < .9 * r['no'] for r in g), 'alike', sum(.9 <= r['no'] / max(r['yes'], 1e-3) <= 1 / .9 for r in g), 'middle distance without, with, old', [round(float(np.median([r[k] for r in g])), 1) for k in ('no', 'yes', 'old')] if g else '')
print('with it is nearer at', [r for r in rows if r['yes'] < .9 * r['no']]); json.dump(rows, open(O / 'discs.json', 'w'))
C, T, S = (np.asarray(part(n), np.float32) / k for n, k in (('chosen', 257), ('trial', 257), ('shot', 1))); up = lambda v: v - np.float32(np.stack([cv2.medianBlur(v[..., c], 5) for c in range(3)], 2)); t, c, s = up(T), mx(up(C)), mx(up(S)); f = []
for k in range(3):
    o = np.max([t[..., j] for j in range(3) if j != k], 0); m = (t[..., k] > 20) & (c[..., k] < .5 * t[..., k]) & (s[..., k] < .5 * t[..., k]) & (o < .4 * t[..., k]) & (t[..., k] == mx(t[..., k])); f += [(float(t[i, j, k]), int(X0 + j), int(Y0 + i), k) for i, j in np.argwhere(m)]
f.sort(reverse=True); print('one-px spots in one colour that neither the chosen file nor the shot has:', len(f), f[:12])
if f: sheet('specks', [tile([v[y - Y0 - 12:y - Y0 + 13, x - X0 - 12:x - X0 + 13] for v in (S, C, T)], f"{x},{y} {'RGB'[k]} {h:.0f}", 7) for h, x, y, k in f[:12]], 3)
# how large must a speck be seen: one px of +60 in one colour, planted by lot at 12 lit places of the trial; at 1, 2, 3 and 6 times
rng = np.random.default_rng(9); P = T[3700 - Y0:3940 - Y0, 4100 - X0:4400 - X0].copy(); Q = P.copy(); at = [(int(rng.integers(10, 230)), int(rng.integers(10, 290)), int(rng.integers(3))) for _ in range(12)]
for i, j, k in at: Q[i, j, k] = min(Q[i, j, k] + 60, 255)
for z in (1, 3): cv2.imwrite(str(O / f'planted-{z}.png'), np.hstack([np.uint8(np.clip(v, 0, 255)).repeat(z, 0).repeat(z, 1) for v in (P, Q)])[..., ::-1])
print('planted', at)
