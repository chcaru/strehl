"""The shot of each place, and shots laid into a copy of `unset`, so that they pass through the same Develop."""
from lib import *
import shutil
from dev import develop
HALF, PAD = 45, 13; R_ = HALF + PAD
def inside(x, y, m=R_): return [q for q, (cx, cy) in enumerate(CENTRES) if cx - 1690 + m <= x < cx + 1690 - m and cy - 1690 + m <= y < cy + 1690 - m]
def sharpest(c, P):
    """{(x, y): (window, middle's shot, ring's shot)}: the shot whose green shares most drawing with the next, in 48 px round the place, and in the ring 24 to 38 px off."""
    out = {}; V = windows(c); yy, xx = np.indices((96, 96)) - 47.5; r = np.maximum(abs(yy), abs(xx)); mid, rim = r < 24, (r >= 24) & (r < 38)
    best = lambda x, y: min(inside(x, y), key=lambda q: abs(y - CENTRES[q][1]) + abs(x - CENTRES[q][0]))
    for q, (x0, y0, w) in enumerate(V):
        T = [p for p in P if inside(*p) and best(*p) == q]
        if not T: continue
        E = np.zeros((2, len(w.numbers) - 1, len(T))); last = None
        for k in range(len(w.numbers)):
            g = np.ascontiguousarray(w.planes[k][..., 1]); b = [band(steady(g[y - y0 - 60:y - y0 + 60, x - x0 - 60:x - x0 + 60]))[12:-12, 12:-12] for x, y in T]
            if last is not None: E[:, k - 1] = [[(u * v)[z].mean() for u, v in zip(b, last)] for z in (mid, rim)]
            last = b
        for p, a, b in zip(T, *E.argmax(1)): out[p] = (q, int(a), int(b))
    return out
def lay(c, name, want):
    """want: {(x, y, window, shot)}. Develops as many layers as the places need; {want: layer's name}. Kept: a layer that is there is used again."""
    f = OUT / f'laid-{name}.json'; M = np.load(OUT / f'matrix-{c}.npy'); lays, at = [], {}
    if f.exists(): return {tuple(k): v for k, v in json.loads(f.read_text())}
    for p in sorted(want):
        for i, l in enumerate(lays):
            if all(max(abs(p[0] - q[0]), abs(p[1] - q[1])) >= 2 * R_ for q in l): l.append(p); at[p] = f'{name}-{i}'; break
        else: lays.append([p]); at[p] = f'{name}-{len(lays) - 1}'
    V = windows(c); print(name, len(at), 'patches in', len(lays), 'layers', flush=True)
    for i, l in enumerate(lays):
        t = TMP / 'laid.tiff'; shutil.copyfile(where(c, 'unset') / 'master.tiff', t); mm = tifffile.memmap(t, mode='r+'); v = np.rot90(mm)
        for q, k in sorted({p[2:] for p in l}):
            x0, y0, w = V[q]; s = w.planes[k]
            for x, y, *z in l:
                if tuple(z) == (q, k): v[y - R_:y + R_, x - R_:x + R_] = s[y - y0 - R_:y - y0 + R_, x - x0 - R_:x - x0 + R_] @ M / DN
        mm.flush(); del v, mm; develop(t, f'{name}-{i}'); t.unlink()
    f.write_text(json.dumps([[p, v] for p, v in at.items()])); return at
