"""The places of u7 that a crop of 4 times does not settle, at 8 times: newer | without the grid | the new file | newer less new, x3 on grey | the fallen colour alone, newer and new, same scale | the sharpest plane where kept."""
from base3 import *
Q = [(2368, 4507, 1), (2496, 4511, 2), (3348, 5711, 2), (2799, 4715, 2), (2779, 4713, 2), (3107, 5589, 0), (2612, 2819, 1), (2498, 4484, 2), (4428, 3343, 0), (3191, 5125, 0), (1854, 4712, 2), (3181, 5144, 1), (4428, 3311, 2), (3919, 5506, 1), (2942, 3015, 2), (2575, 2977, 1)] if len(sys.argv) < 2 else json.loads(sys.argv[1])
cubes = {n: np.load(O / f'cubes-{n}.npz') for n in WINDOWS}; V = [arr(q) for q in (NEWER, NOGRID, BOTH)]; t = []; h = 13; gray = lambda q, lo, hi: np.repeat(np.clip((q - lo) / max(hi - lo, 1e-6) * 235, 0, 255)[..., None], 3, 2)
for x, y, c in Q:
    v = [crop(q, x, y, h) for q in V]; li = min(3., 225 / max(float(np.percentile(v[0], 97)), 1)); lo, hi = np.percentile(v[0][..., c], [2, 99]); cells = [v[0] * li, v[1] * li, v[2] * li, 128 + 3 * (v[2] - v[0]), gray(v[0][..., c], lo, hi), gray(v[2][..., c], lo, hi)]; w = f"{x},{y} {'rgb'[c]} heights " + ' '.join(str(height(q, x, y).round().astype(int).tolist()) for q in V)
    for n, z in cubes.items():
        if f'{x},{y}' in z: a = np.float32(z[f'{x},{y}']); e = [float((ff(p)[16:33, 16:33] ** 2).sum() / p[12:37, 12:37].mean() ** 2) for p in a]; k = int(np.argmax([np.median(e[max(i - 1, 0):i + 2]) for i in range(len(e))])); p = a[max(k - 1, 0):k + 2].mean(0)[24 - h:25 + h, 24 - h:25 + h]; cells.append(np.clip(p * (v[0].reshape(-1, 3).mean(0) * li / p.reshape(-1, 3).mean(0)), 0, 255)); w += f' plane {k}'; break
    else: cells.append(v[0] * 0)
    t.append(tile(cells, w, 6))
for i in range(0, len(t), 8): sheet(f'u8-{i // 8}', t[i:i + 8])
