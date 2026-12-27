"""Mask pieces in finished light: the cure through the same finish, the trial, the trial with the mask's edge. Large ones (over 2,000 px) and the outline's at 2:1, 40 by lot (seed 2801) at 3:1."""
from rv import *
V = {k: np.load(R / f'out/{k}.npy', mmap_mode='r') for k in ('same', 'new')}; mm = np.load(R / 'out/mask-file.npy', mmap_mode='r'); H, W = mm.shape
on = (np.asarray(mm) >= 128).astype(np.uint8); n, lab, st, mid = cv2.connectedComponentsWithStats(on, None, None, None, 8, cv2.CV_32S); win = []
for nm in NAMES: w = inner(nm); (x, y), (h, wd) = w.where(0, 0), w.shape; win.append((x, y, x + wd, y + h))
P = []
for i in range(1, n):
    x, y = mid[i][0] - 44, mid[i][1] + 181; P.append((int(st[i, 4]), int(x), int(y), int(st[i, 2]), int(st[i, 3]), any(a <= x < c and b <= y < d for a, b, c, d in win)))
P.sort(reverse=True); json.dump(P, open(R / 'out/pieces-trial.json', 'w')); big = [p for p in P if p[0] > 2000]; print(len(P), 'pieces;', len(big), 'over 2,000 px,', sum(not p[5] for p in big), 'of them outside the windows')
rest = [p for p in P if p[0] <= 2000 and not p[5]]; lot = [rest[k] for k in np.random.default_rng(2801).permutation(len(rest))[:40]]; print('lot', [(p[1], p[2], p[0]) for p in lot])
def page(name, some, z, half, per):
    rows = []
    for px, x, y, w, h, _ in some:
        p = half or (min(max(w, 60) // 2 + 14, 155), min(max(h, 60) // 2 + 14, 155)); a, b = (p, p) if half else p; X, Y = min(max(x + 44, a), W - a), min(max(y - 181, b), H - b); s = np.s_[Y - b:Y + b, X - a:X + a]
        t = [cv2.resize((np.asarray(V[k][s]) >> 8).astype(np.uint8)[..., ::-1], None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST) for k in ('same', 'new')]; e = t[1].copy(); cv2.drawContours(e, cv2.findContours(cv2.resize((np.asarray(mm[s]) >= 128).astype(np.uint8), None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, (255, 60, 255), 1)
        r = np.hstack([np.pad(v, ((0, 2), (0, 4), (0, 0))) for v in (*t, e)]); bar = np.zeros((15, r.shape[1], 3), np.uint8); cv2.putText(bar, f'{x},{y} {px}px: cure | trial | edge', (2, 11), 0, .38, (255, 255, 255), 1, cv2.LINE_AA); rows.append(np.vstack([bar, r]))
    cols = [rows[i:i + per] for i in range(0, len(rows), per)]
    for i in range(0, len(cols), 2):
        c = [np.vstack([np.pad(r, ((0, 0), (0, max(q.shape[1] for q in g) - r.shape[1]), (0, 0))) for r in g]) for g in cols[i:i + 2]]; hh = max(v.shape[0] for v in c); cv2.imwrite(str(R / f'look/{name}-{i // 2}.png'), np.hstack([np.pad(v, ((0, hh - v.shape[0]), (0, 10), (0, 0))) for v in c])); print(name, i // 2, hh)
page('big', big, 2, None, 2)
page('rim', [p for p in P if any(abs(p[1] - a) + abs(p[2] - b) < 60 for a, b in ((4808, 6569), (4299, 6900), (4966, 6127)))], 2, None, 2)
page('lot', lot, 3, 42, 5)
