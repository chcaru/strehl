"""Was a fallen light sharper in another depth than the one the mend was made from? In the shots alone, so no finish comes in: its height (own px, middle of three planes, root of the light,
one tint) in the planes whose drawing about it is like the newer final's (.6), over its height at the mend's own shot. Over 1.25, or no light at all at the mend's shot: for the eye."""
from base import *
N, C, S = pic('newer'), pic('candidate'), pic('shots-whole'); yy, xx = np.mgrid[-15:16, -15:16]; rr = np.hypot(yy, xx); near = rr < 5.2; ring = (rr > 2.8) & (rr < 5.6); fine = lambda m: cv2.GaussianBlur(m, (0, 0), .5) - cv2.GaussianBlur(m, (0, 0), 2.2)
def like(a, V):
    f = np.stack([fine(a[..., c]) for c in range(3)], -1)[near]; f = f - f.mean(0); o = []
    for p in V: g = np.stack([fine(p[..., c]) for c in range(3)], -1)[near]; g = g - g.mean(0); o.append(float((f * g).sum() / np.sqrt((f * f).sum() * (g * g).sum() + 1e-9)))
    return np.array(o)
def rise(p): m = cv2.GaussianBlur(p.max(2), (0, 0), .6); q = m[ring]; return float(m[rr < 1.6].max() - np.median(q))
M = json.loads((O / 'match.json').read_text()); who, mends = parts(); got, tiles = [], []
for n in WINDOWS:
    z = np.load(O / f'planes-{n}.npz'); at = [tuple(q[:2]) for q in z['at'].tolist()]; V = z['light']
    for r in [r for r in M if r['window'] == n]:
        x, y = r['x'], r['y']; v = np.sqrt(np.maximum(V[at.index((x, y))], 0)); a, b, s = (np.float32(q[y - Y - 15:y - Y + 16, x - 15:x + 16]) / 257 for q in (N, C, S)); tint = a.mean((0, 1)) / np.maximum(v.mean((1, 2)), 1e-6); v = v * tint[:, None, None]
        L = like(a, v); h = np.array([rise(p) for p in v]); h3 = np.array([np.median(h[max(k - 1, 0):k + 2]) for k in range(len(h))]); k0 = r['its shot']; ok = np.nonzero(L >= .6)[0]
        if not len(ok): continue
        k = int(ok[h3[ok].argmax()]); r |= {'at the mend\'s shot': round(float(h3[k0])), 'best': [k, round(float(h3[k])), round(float(L[k]), 2)], 'planes of the mend': mends[r['mend']]['planes']}
        if h3[k] > 1.25 * max(h3[k0], 1) and h3[k] >= 3: got.append(r); w = lambda q: np.uint8(np.clip(q, 0, 255)).repeat(5, 0).repeat(5, 1); t = np.hstack([np.pad(w(q), ((16, 2), (1, 1), (0, 0))) for q in (a, b, s, v[max(k - 2, 0)], v[k], v[min(k + 2, len(v) - 1)], v[k0])]); cv2.putText(t, f"{x},{y} {r['hat']} newer|cand|shot whole|planes {k}-2 {k} {k}+2 height {h3[k]:.0f} like {L[k]:.2f}|mend's shot {k0} height {h3[k0]:.0f}", (3, 12), 0, .42, (255,) * 3, 1); tiles.append(t)
print(len(got), 'for the eye')
for r in got: print((r['x'], r['y']), r['hat'], 'best', r['best'], 'mend shot', r['its shot'], r["at the mend's shot"], r['planes of the mend'])
for k in range(0, len(tiles), 10): cv2.imwrite(str(O / f'r8-{k // 10}.png'), np.vstack(tiles[k:k + 10])[..., ::-1])
