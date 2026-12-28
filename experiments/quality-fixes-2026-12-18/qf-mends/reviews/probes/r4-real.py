"""Is a fallen light a thing in the shots? A thing stands still and is highest in one depth; the rim of a blurred disc walks from plane to plane.
For each: contrast (height over the ring at 3 to 5.5 px, over that ring) in the newer final, the candidate, and in each plane (root of the light, middle of three planes);
the plane where the spot is sharpest; how far its top walks over the planes beside it. Sheets of all, sorted by how much of a thing it is. Control: 300 px by lot of the same crops."""
from base import *
N, C = pic('newer'), pic('candidate'); yy, xx = np.mgrid[-15:16, -15:16]; rr = np.hypot(yy, xx); ring = (rr > 2.8) & (rr < 5.6)
def con(v, dy=0, dx=0):
    m = cv2.GaussianBlur(v.max(2), (0, 0), .5); r = np.hypot(yy - dy, xx - dx); q = np.median(m[(r > 2.8) & (r < 5.6)]); return float((m[r < 1.6].max() - q) / (q + 1e-6)), float(q)
def through_planes(v, dy=0, dx=0):
    root = np.sqrt(np.maximum(v, 0)); c = np.array([con(p, dy, dx)[0] for p in root]); c3 = np.convolve(np.pad(c, 1, 'edge'), [1 / 3] * 3, 'valid')
    fine = np.array([(lambda m: float(m[15 + dy, 15 + dx]))(cv2.GaussianBlur(p.max(2), (0, 0), .7) - cv2.GaussianBlur(p.max(2), (0, 0), 1.8)) for p in root]); f3 = np.convolve(np.pad(fine, 1, 'edge'), [1 / 3] * 3, 'valid'); k = int(f3.argmax()); walk = []
    for j in range(max(k - 3, 0), min(k + 4, len(v))):
        m = cv2.GaussianBlur(root[j].max(2), (0, 0), .7); m = m - cv2.GaussianBlur(root[j].max(2), (0, 0), 3); w = np.where(np.hypot(yy - dy, xx - dx) < 3.6, m, -9); a = np.unravel_index(w.argmax(), w.shape); walk.append(np.hypot(a[0] - 15 - dy, a[1] - 15 - dx))
    return c3[k], k, float(np.mean(np.array(walk) < 1.6)), c3
fell = {tuple(g[:2]): g[2:] for g in json.loads((O / 'fell.json').read_text())['fell']}; his = {(o['x'], o['y']): (o['before'], o['after']) for o in json.loads((A / 'out/check-lights.json').read_text())['fell']}; rows = []; tiles = []; lot = []; rng = np.random.default_rng(7); who, mends = parts()
for name in WINDOWS:
    z = np.load(O / f'planes-{name}.npz'); at = z['at']; V = z['light']
    for (x, y, mine), v in zip(at.tolist(), V):
        if any(r['x'] == x and r['y'] == y for r in rows): continue
        a, b = (np.float32(p[y - Y - 15:y - Y + 16, x - 15:x + 16]) / 257 for p in (N, C)); s, k, still, c3 = through_planes(v); (ca, la), (cb, lb) = con(a), con(b); h = fell.get((x, y)) or his[x, y]
        rows.append({'x': x, 'y': y, 'window': name, 'mine': bool(mine), 'height': list(h), 'contrast newer': round(ca, 3), 'candidate': round(cb, 3), 'shot': round(float(s), 3), 'plane': k, 'stands still': round(still, 2), 'mend': int(who[y - Y, x]), 'light newer': round(la), 'light candidate': round(lb)})
        w = lambda q: np.uint8(np.clip(q, 0, 255)).repeat(5, 0).repeat(5, 1); t = [w(a), w(b)]
        for j in (-6, -3, -1, 0, 1, 3, 6): p = np.sqrt(np.maximum(v[np.clip(k + j, 0, len(v) - 1)], 0)); p = np.stack([p[..., c] * a[..., c].mean() / max(p[..., c].mean(), 1e-6) for c in range(3)], -1); t.append(w(p))
        rows[-1]['tile'] = np.hstack([np.pad(q, ((16, 2), (1, 1), (0, 0))) for q in t])
        for _ in range(2): dy, dx = rng.integers(-8, 9, 2); s2, _, st2, _ = through_planes(v[:, :, :], int(dy), int(dx)); lot.append((s2, st2))
def score(r): return min(r['shot'] / max(r['contrast newer'], .02), 1.5) * r['stands still']
rows.sort(key=lambda r: -score(r))
for i, r in enumerate(rows):
    r['score'] = round(score(r), 2); t = r.pop('tile'); cv2.putText(t, f"{i}: {r['x']},{r['y']} height {r['height'][0]:.0f}>{r['height'][1]:.0f} contrast {r['contrast newer']:.2f}>{r['candidate']:.2f} shot {r['shot']:.2f} still {r['stands still']} plane {r['plane']}: newer | candidate | planes -6 -3 -1 0 1 3 6", (3, 12), 0, .42, (255,) * 3, 1); tiles.append(t)
json.dump(rows, open(O / 'real.json', 'w'), indent=0)
for k in range(0, len(tiles), 9): cv2.imwrite(str(O / f'r4-{k // 9:02d}.png'), np.vstack(tiles[k:k + 9])[..., ::-1])
lot = np.array(lot); print(len(rows), 'lights; by lot: stands still', np.quantile(lot[:, 1], [.5, .75, .9]).round(2), 'contrast', np.quantile(lot[:, 0], [.5, .75, .9]).round(3)); q = np.array([r['stands still'] for r in rows]); s = np.array([r['shot'] for r in rows]); a, b = (np.array([r[t] for r in rows]) for t in ('contrast newer', 'candidate'))
print('stand still at .85 or more', (q >= .85).sum(), '; and half the newer contrast in the shot', ((q >= .85) & (s >= .5 * a)).sum(), '; and the candidate under .8 of the shot too', ((q >= .85) & (s >= .5 * a) & (b < .8 * np.minimum(s, a))).sum())
