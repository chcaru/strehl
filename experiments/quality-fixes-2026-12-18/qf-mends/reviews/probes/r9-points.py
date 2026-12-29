"""The fallen lights that are points in the shots: a top within 1.5 px of the place in four of the five planes about some plane near focus (within 8 of the mend's shot), over twice the noise there.
Then: is the candidate lower than the shot itself, taken through the same finish (the lane's array, beside it the mean of its hat and the newer's)? Crops at 10 times."""
from base import *
N, C, S = pic('newer'), pic('candidate'), pic('shots-whole'); yy, xx = np.mgrid[-15:16, -15:16]; rr = np.hypot(yy, xx); M = json.loads((O / 'match.json').read_text()); got, tiles = [], []
def tops(p):
    m = cv2.GaussianBlur(p.max(2), (0, 0), .7); d = m - cv2.GaussianBlur(p.max(2), (0, 0), 2.2); t = (d == cv2.dilate(d, np.ones((3, 3)))) & (rr < 1.6); s = 1.4826 * np.median(np.abs(d[(rr > 5) & (rr < 13)] - np.median(d[(rr > 5) & (rr < 13)]))); return float(d[t].max() / (s + 1e-9)) if t.any() else 0.
for n in WINDOWS:
    z = np.load(O / f'planes-{n}.npz'); at = [tuple(q[:2]) for q in z['at'].tolist()]; V = z['light']
    for r in [r for r in M if r['window'] == n]:
        x, y = r['x'], r['y']; v = np.sqrt(np.maximum(V[at.index((x, y))], 0)); k0 = r['its shot']; ks = range(max(k0 - 10, 0), min(k0 + 11, len(v))); t = np.array([tops(v[k]) for k in ks]); run = [((t[i:i + 5] > 2).sum(), t[i:i + 5].mean(), ks[i + 2]) for i in range(len(t) - 4)]; b = max(run)
        if b[0] < 4: continue
        r |= {'planes with a top': int(b[0]), 'over the spread': round(float(b[1]), 1), 'about plane': int(b[2])}; got.append(r); a, c, s = (np.float32(q[y - Y - 10:y - Y + 11, x - 10:x + 11]) / 257 for q in (N, C, S)); p = v[b[2]][5:26, 5:26]; p = np.stack([p[..., q] * c[..., q].mean() / max(p[..., q].mean(), 1e-6) for q in range(3)], -1); p0 = v[k0][5:26, 5:26]; p0 = np.stack([p0[..., q] * c[..., q].mean() / max(p0[..., q].mean(), 1e-6) for q in range(3)], -1)
        t = np.hstack([np.pad(np.uint8(np.clip(q, 0, 255)).repeat(7, 0).repeat(7, 1), ((16, 2), (1, 1), (0, 0))) for q in (a, c, s, p0, p)]); cv2.putText(t, f"{x},{y} {r['hat']} newer|cand|shot {k0} whole|shot {k0}|plane {b[2]} ({b[0]}, {b[1]:.1f})", (3, 12), 0, .42, (255,) * 3, 1); tiles.append(t)
json.dump(got, open(O / 'points.json', 'w'), indent=0); print(len(got), 'points of', len(M))
for r in sorted(got, key=lambda r: -r['over the spread']): print((r['x'], r['y']), r['hat'], 'planes', r['planes with a top'], 'over spread', r['over the spread'], 'about', r['about plane'], 'mend shot', r['its shot'])
tiles += [tiles[0] * 0] * (-len(tiles) % 2)
for k in range(0, len(tiles), 18): cv2.imwrite(str(O / f'r9-{k // 18}.png'), np.vstack([np.hstack(tiles[i:i + 2]) for i in range(k, min(k + 18, len(tiles)), 2)])[..., ::-1])
