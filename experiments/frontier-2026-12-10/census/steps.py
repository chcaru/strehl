"""Census lane, part 2: where are the large measured depth steps? Lists places where two depth cells 2 cells
apart (32 master px) both carry a measured peak (contrast page >= cmin) and differ most in focus plane.

  python steps.py <tag> [n=12] [cmin=8] [gap=2]
Prints master coordinates of the step centre, the two focus planes, the direction, and the linear master's
mean luminance (in tone whites) on each side, so a bright-over-dark or dark-over-bright site can be chosen.
"""
import pathlib, sys
import numpy as np, tifffile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import look
pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
tag = pos[0]; n = int(kv.get('n', 12)); cmin = float(kv.get('cmin', 8)); gap = int(kv.get('gap', 2)); lmin = float(kv.get('lmin', 0))
d = tifffile.imread(str(look.SCR / 'out' / tag / 'result.depth.tif'))
m = look.master(tag); white, _ = look.master_white(tag)
f, c = d[0], d[1]
cands = []
for axis, name in ((1, 'x'), (0, 'y')):
    a = np.take(f, range(gap, f.shape[axis]), axis=axis); b = np.take(f, range(0, f.shape[axis] - gap), axis=axis)
    ca = np.take(c, range(gap, f.shape[axis]), axis=axis); cb = np.take(c, range(0, f.shape[axis] - gap), axis=axis)
    s = np.where((ca >= cmin) & (cb >= cmin), a - b, 0)
    for i in np.argsort(np.abs(s).ravel())[::-1][:4000]:
        y, x = np.unravel_index(i, s.shape)
        cands.append((abs(s[y, x]), name, int(x), int(y), float(b[y, x]), float(a[y, x])))
cands.sort(reverse=True)
taken = []
for s, name, x, y, fb, fa in cands:
    X, Y = (x + (gap / 2 if name == 'x' else 0)) * 16 + 8, (y + (gap / 2 if name == 'y' else 0)) * 16 + 8
    if any(abs(X - tx) < 300 and abs(Y - ty) < 300 for tx, ty in taken):
        continue
    taken.append((X, Y))
    def lum(cx, cy):
        t = np.asarray(m[cy * 16:cy * 16 + 16, cx * 16:cx * 16 + 16, :3], np.float32)
        return float((t @ np.array([0.2126, 0.7152, 0.0722], np.float32)).mean() / white)
    l0 = lum(x, y); l1 = lum(x + gap, y) if name == 'x' else lum(x, y + gap)
    if min(l0, l1) < lmin:
        taken.pop(); continue
    print('%s step %5.1f planes at master (%5d, %5d) along %s: plane %5.1f (lum %.3f) -> %5.1f (lum %.3f)' % (tag, s, X, Y, name, fb, l0, fa, l1))
    if len(taken) >= n:
        break
