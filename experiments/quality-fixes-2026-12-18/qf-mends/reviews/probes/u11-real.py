"""The places where the shot stands with the newer merge (u10), joined within 7 px, at 7 times: newer | the new file | the sharp shot of u10 (mean of three) | the fallen colour alone in the three (each on its own scale, 2 to 99 %)."""
from base3 import *
R = [o for o in json.loads((O / 'side.json').read_text()) if o[-1]]; P = []
for o in R:
    for p in P:
        if any(np.hypot(o[0] - q[0], o[1] - q[1]) < 7 for q in p): p.append(o); break
    else: P.append([o])
cubes = {n: np.load(O / f'cubes-{n}.npz') for n in WINDOWS}; V = [arr(q) for q in (NEWER, BOTH)]; h = 12; t = []; gray = lambda q: np.repeat(np.clip((q - np.percentile(q, 2)) / max(np.percentile(q, 99) - np.percentile(q, 2), 1e-6) * 235, 0, 255)[..., None], 3, 2)
print(len(P), 'places')
for p in P:
    o = max(p, key=lambda o: o[3] - o[4]); x, y, c = o[0], o[1], 'rgb'.index(o[2]); z = next(q[f'{x},{y}'] for q in cubes.values() if f'{x},{y}' in q); k = int(o[8]); a, b = (crop(v, x, y, h) for v in V); s = np.float32(z[max(k - 1, 0):k + 2]).mean(0)[24 - h:25 + h, 24 - h:25 + h]; s = np.clip(s * (a.reshape(-1, 3).mean(0) / s.reshape(-1, 3).mean(0)), 0, 255); li = min(3., 225 / max(float(np.percentile(a, 97)), 1)); w = f'{x},{y} ' + ' '.join(f'{q[2]}{q[3]:.0f}>{q[4]:.0f} (light {q[5]} {q[6]} shot {q[7]})' for q in p[:3]) + f' plane {k}'; print(w); t.append(tile([a * li, b * li, np.clip(s * li, 0, 255), gray(a[..., c]), gray(b[..., c]), gray(s[..., c])], w, 7))
for i in range(0, len(t), 8): sheet(f'u11-{i // 8}', t[i:i + 8])
