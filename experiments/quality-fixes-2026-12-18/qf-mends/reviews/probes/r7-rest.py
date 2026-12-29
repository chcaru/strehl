"""The lights that no plane matches (r5 left them out), for the eye: newer, candidate, the plane most like the newer, the lane's shot through the finish."""
from base import *
Z = {n: np.load(O / f'planes-{n}.npz') for n in WINDOWS}; N, C, S = pic('newer'), pic('candidate'), pic('shots-whole'); R_ = [r for r in json.loads((O / 'match.json').read_text()) if not (r['like'] >= .5 and max(r['its rise -2..2'][1:4]) >= .4 * max(r['rise newer'], 6))]; t = []
L = {n: Z[n]['light'] for n in ()}
for n in WINDOWS:
    at = [tuple(q[:2]) for q in Z[n]['at'].tolist()]; V = Z[n]['light']
    for r in [r for r in R_ if r['window'] == n]:
        x, y = r['x'], r['y']; a, b, s = (np.float32(v[y - Y - 15:y - Y + 16, x - 15:x + 16]) / 257 for v in (N, C, S)); p = np.sqrt(np.maximum(V[at.index((x, y))][r['shot of the newer']], 0)); p = np.stack([p[..., c] * a[..., c].mean() / max(p[..., c].mean(), 1e-6) for c in range(3)], -1)
        q = np.hstack([np.pad(np.uint8(np.clip(v, 0, 255)).repeat(4, 0).repeat(4, 1), ((14, 2), (1, 1), (0, 0))) for v in (a, b, p, s)]); cv2.putText(q, f"{x},{y} {r['hat']} p{r['shot of the newer']} {r['like']}", (3, 11), 0, .4, (255,) * 3, 1); t.append(q)
print(len(t)); t += [t[0] * 0] * (-len(t) % 3)
for k in range(0, len(t), 36): cv2.imwrite(str(O / f'r7-{k // 36}.png'), np.vstack([np.hstack(t[i:i + 3]) for i in range(k, min(k + 36, len(t)), 3)])[..., ::-1])
