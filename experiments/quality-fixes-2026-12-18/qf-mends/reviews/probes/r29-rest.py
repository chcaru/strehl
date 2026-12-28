"""The fallen tops of any colour that no sheet has shown yet (r25's 809 less what r5, r7, r8, r11 and r26 drew), tops of one place joined. With the best plane within 12 of the mend's shot for that colour (five planes'
mean, a top there), however weak. python r29-rest.py <window> writes the list and the crops; `sheet` draws: newer, candidate, shot, that plane."""
from base import *
if sys.argv[1] != 'sheet':
    n = sys.argv[1]; N, C, S = pic('newer'), pic('candidate'), pic('shots-whole'); who, mends = parts(); w = win(n); x0, y0 = w.where(0, 0); H, W = w.shape; R0 = 12; yy, xx = np.mgrid[-6:7, -6:7]; rr = np.hypot(yy, xx); K = ((rr < 1.3) / (rr < 1.3).sum() - ((rr > 2.8) & (rr < 5.6)) / ((rr > 2.8) & (rr < 5.6)).sum()).astype(np.float32); ff = lambda a: cv2.filter2D(a, cv2.CV_32F, K); mx = lambda a: cv2.dilate(a, np.ones((3, 3), np.uint8))
    seen = [(r['x'], r['y']) for r in json.loads((R / 'out/match.json').read_text())] + [(r['x'], r['y']) for r in json.loads((O / 'colours.json').read_text())]; L = []
    if TWO:                                                                  # the second candidate: all that was looked at in the first and has not moved since, by out/rest-*.json
        first = R / 'out'; m2 = np.load(O / 'round.npy', mmap_mode='r'); old = [(r['x'], r['y']) for f in ('match.json', 'colours.json') for r in json.loads((first / f).read_text())] + [(r['x'], r['y']) for r in json.loads((first / f'rest-{n}.json').read_text()) if r['z'] > -8 and (r['v'][0] >= 8 or r['rise'] > .5 and r['z'] > .8)]; seen = [(r['x'], r['y']) for r in json.loads((O / 'colours.json').read_text())] + [(x, y) for x, y in old if m2[y - Y - 4:y - Y + 5, x - 4:x + 5].max() < .5]
    for i in [i for i, m in enumerate(mends) if m['window'] == n]:
        j, k = np.nonzero(who == i); s = (max(j.min() - 12, 0), j.max() + 13, max(k.min() - 12, 0), k.max() + 13); g = np.s_[s[0]:s[1], s[2]:s[3]]; a, b, c = (ff(np.float32(v[g]) / 257) for v in (N, C, S)); on = cv2.dilate((who[g] == i).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; t = (a == mx(a)) & (a > 6) & (mx(b) < .8 * a) & on[..., None]
        for y, x, ch in sorted(np.argwhere(t).tolist(), key=lambda q: -a[tuple(q)]):
            X, Y_ = x + s[2], y + s[0] + Y
            if any(abs(X - p) < 3 and abs(Y_ - q) < 3 for p, q in seen): continue
            seen.append((X, Y_)); L.append({'x': int(X), 'y': int(Y_), 'colour': 'rgb'[ch], 'v': [round(float(a[y, x, ch])), round(float(mx(b)[y, x, ch])), round(float(mx(c)[y, x, ch]))], 'k0': mends[i]['shot'], 'w': n})
    V = np.zeros((len(L), 2 * R0 + 1, 33, 33, 3), np.float32)
    for k in range(len(w.numbers)):
        q = [q for q, r in enumerate(L) if abs(k - r['k0']) <= R0]
        if q:
            p = w.planes[k]
            for z in q: r = L[z]; V[z, k - r['k0'] + R0] = np.asarray(p[r['y'] - y0 - 16:r['y'] - y0 + 17, r['x'] - x0 - 16:r['x'] - x0 + 17], np.float32)
    best = np.zeros((len(L), 33, 33, 3), np.float32)
    for z, r in enumerate(L):
        v = np.sqrt(np.maximum(V[z], 0)); ch = 'rgb'.index(r['colour']); f = np.array([ff(p)[..., ch] for p in v]); m = np.array([f[d - 2:d + 3].mean(0) for d in range(2, 23)]); q = m[:, 15:18, 15:18].max((1, 2)); top = np.array([q[d] >= m[d, 14:19, 14:19].max() - 1e-9 for d in range(21)]); sc = np.where(top, q, -9); d = int(sc.argmax()); at = m[d][7:-7, 7:-7]; r |= {'depth': r['k0'] + d + 2 - R0, 'z': round(float(sc[d] / (1.4826 * np.median(np.abs(at - np.median(at))) + 1e-6)), 1), 'rise': round(float(sc[d]), 2)}; best[z] = v[d + 1:d + 4].mean(0)
    json.dump(L, open(O / f'rest-{n}.json', 'w')); np.save(O / f'rest-{n}.npy', best); z = np.array([r['z'] for r in L]); print(n, len(L), 'unseen places; with a top in the planes', int((z > -9).sum()), 'z over 1:', int((z > 1).sum()))
else:
    N, C, S = pic('newer'), pic('candidate'), pic('shots-whole'); t = []; T_ = []
    for n in WINDOWS:
        B = np.load(O / f'rest-{n}.npy')
        for r, b in zip(json.loads((O / f'rest-{n}.json').read_text()), B): T_.append((r, b))
    T_ = [q for q in T_ if TWO or q[0]['rise'] > .5 and q[0]['z'] > .8]; T_.sort(key=lambda q: -q[0]['z']); h = 9
    for i, (r, b) in enumerate(T_):
        x, y = r['x'], r['y']; s = np.s_[y - Y - h:y - Y + h + 1, x - h:x + h + 1]; a, c, d = (np.float32(v[s]) / 257 for v in (N, C, S)); p = b[16 - h:17 + h, 16 - h:17 + h]; m = p.max(2) <= np.quantile(p.max(2), .7); p = p * (c[m].mean(0) / np.maximum(p[m].mean(0), 1e-6)); g = np.hstack([np.pad(np.uint8(np.clip(q, 0, 255)).repeat(6, 0).repeat(6, 1), ((14, 2), (1, 1), (0, 0))) for q in (a, c, d, p)]); cv2.putText(g, f"{i}: {x},{y} {r['colour']} {r['v'][0]}>{r['v'][1]} s{r['v'][2]} p{r['depth']-r['k0']:+d} z{r['z']}", (2, 11), 0, .4, (255,) * 3, 1); t.append(g)
    print(len(t), 'drawn'); t += [t[0] * 0] * (-len(t) % 4)
    for k in range(0, len(t), 56): cv2.imwrite(str(O / f'r29-{k // 56}.png'), np.vstack([np.hstack(t[i:i + 4]) for i in range(k, min(k + 56, len(t)), 4)])[..., ::-1])
