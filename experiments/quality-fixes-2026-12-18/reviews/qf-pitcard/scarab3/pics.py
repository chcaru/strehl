"""Shots laid into a copy of a master, so that they pass through the same Develop as the pictures; and the crops."""
from lib3 import *
import shutil, subprocess
from scipy import ndimage as nd
SEEN = Q / 'seen'; HALF, PAD = 45, 13
_s = {}
def seen(a, t):
    if (a, t) not in _s: _s[a, t] = np.rot90(tifffile.memmap(SEEN / ('%s-%s.tiff' % (a, t)), mode='r'))
    return _s[a, t]
def cut(a, t, x, y, h=HALF): return np.round(np.asarray(seen(a, t)[y - h:y + h, x - h:x + h]) / 257).astype('u1')
def sharpest(P):
    """The shot with the most drawing shared with the next, in 49 px round each place."""
    out = {}; b_ = lambda c: (gb(steady(c), .8) - gb(steady(c), 2.5))[10:-10, 10:-10]
    for k in WIN:
        T = [p for p in P if within(*p, HALF + PAD)[:1] == [k]]; x0, y0, *_ = frame(WIN[k])
        if not T: continue
        E = np.zeros((181, len(T))); last = None
        for q in range(182):
            g = plane(WIN[k], q, (1,))[..., 0]; b = [b_(g[y - y0 - 34:y - y0 + 34, x - x0 - 34:x - x0 + 34]) for x, y in T]
            if last is not None: E[q - 1] = [(u * v).mean() for u, v in zip(b, last)]
            last = b
        for p, q in zip(T, E.argmax(0)): out[p] = (k, int(q))
    return out
def lay(name, want):
    """want: {(x, y): (window, shot)}. Writes seen/<name>-<n>-{n,b}.tiff in as many layers as the places need; returns {(x, y): layer}."""
    lays, where = [], {}
    for p in want:
        for i, l in enumerate(lays):
            if all(max(abs(p[0] - q[0]), abs(p[1] - q[1])) >= 2 * (HALF + PAD) for q in l): l.append(p); where[p] = '%s%d' % (name, i); break
        else: lays.append([p]); where[p] = '%s%d' % (name, len(lays) - 1)
    for i, l in enumerate(lays):
        f = SEEN / 'laid.tiff'; shutil.copyfile('G:/strehl-work/qf-pitcard/whole/scarab-cure3/master.tiff', f); mm = tifffile.memmap(f, mode='r+'); v = np.rot90(mm); m = HALF + PAD
        for k, q in sorted({want[p] for p in l}):
            x0, y0, *_ = frame(WIN[k]); s = plane(WIN[k], q)
            for x, y in l:
                if want[x, y] == (k, q): v[y - m:y + m, x - m:x + m] = s[y - y0 - m:y - y0 + m, x - x0 - m:x - x0 + m] @ M
        mm.flush(); del v, mm
        for t in 'nb': subprocess.run([sys.executable, '-B', str(Q / 'dev.py'), str(f), '%s%d' % (name, i), t], check=True)
        f.unlink()
    return where
