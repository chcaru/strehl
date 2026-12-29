"""All the places of u3 that are not as in the third candidate, joined within 6 px, each beside its own best plane where a window holds it (the plane at which the fallen colour stands highest over its ring, mean of
three): newer | the fallen colour alone, newer | the same, new | new | that plane | that colour in the plane. The words: heights newer > new, the merge's and the best plane's height in the light, its depth, and P where it peaks."""
from base3 import *
G = [r for r in json.loads((O / 'fell-both.json').read_text()) if r['zone'] == 'grid']; dep = {}; cubes = {}
for n in WINDOWS:
    cubes[n] = np.load(O / f'cubes-{n}.npz')
    for d in json.loads((O / f'depth-{n}.json').read_text()): dep[d['x'], d['y']] = (n, d)
V = [arr(q) for q in (NEWER, BOTH)]; P = []
for r in sorted(G, key=lambda r: r['new'] - r['newer']):
    for p in P:
        if any(np.hypot(r['x'] - q['x'], r['y'] - q['y']) < 6 for q in p): p.append(r); break
    else: P.append([r])
h = 12; t = []; rec = []; gray = lambda q, lo, hi: np.repeat(np.clip((q - lo) / max(hi - lo, 1e-6) * 235, 0, 255)[..., None], 3, 2)
for i, p in enumerate(P):
    r = p[0]; x, y, c = r['x'], r['y'], r['c']; a, b = (crop(v, x, y, h) for v in V); lo, hi = np.percentile(a[..., c], [2, 99]); cells = [a, gray(a[..., c], lo, hi), gray(b[..., c], lo, hi), b]; w = f'{i}: {x},{y} ' + ' '.join(f"{'rgb'[q['c']]}{q['newer']:.0f}>{q['new']:.0f}" for q in p[:4]) + (f' +{len(p) - 4}' if len(p) > 4 else ''); k = None
    if (x, y) in dep:
        n, d = dep[x, y]; q = d['rgb'[c]]; k = q[1]; z = cubes[n][f'{x},{y}']; s = np.float32(z[max(k - 1, 0):k + 2]).mean(0)[24 - h:25 + h, 24 - h:25 + h]; cells += [np.clip(s * (a.reshape(-1, 3).mean(0) / s.reshape(-1, 3).mean(0)), 0, 255), gray(s[..., c], *np.percentile(s[..., c], [2, 99]))]; w += f" | merge {d['merge'][c]:.1f} plane {q[0]:.1f} at {k}{' P' if q[3] else ''}"
    else: cells += [a * 0, a * 0]
    rec.append(w); t.append(tile(cells, w, 4))
print(len(G), 'tops', len(P), 'places, in a window', sum('merge' in w for w in rec)); [print(w) for w in rec]
for i in range(0, len(t), 30): sheet(f'u7-{i // 30}', t[i:i + 30], 3)
