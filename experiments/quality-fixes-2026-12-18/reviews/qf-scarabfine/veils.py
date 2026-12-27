"""Slabs, veils and new dark that `on` lays and the others do not: python -B veils.py <window>. Smooth light (4 px) of each finished arm, all three
colours in the master's space, against ALL planes within 5 of the sharp one (their least and most, taken to the master's colours). A px is a fault
where a colour stands over the most by a quarter and 6 DN, or under the least by as much. Pieces of 60 px or more, listed by size x depth; a map."""
from rv import *
name = sys.argv[1]; w, v, g = inner(name), wide(name), Grid(name); fw = np.load(R / 'out' / 'forward-scarab.npy') ; un = 1 / fw[1, 1]
(x0, y0), (x1, y1) = v.where(0, 0), w.where(0, 0); d = np.load(R / 'out' / f'pairs-{name}.npz'); n = len(w.numbers)
lay = np.full((len(g.ys), len(g.xs)), 0, np.float32); lay.ravel()[:] = d['pair']
k = np.repeat(np.repeat(np.int32(lay), 40, 0), 40, 1); top, left = g.ys[0] - 20, g.xs[0] - 20; H, W = k.shape; S = np.s_[top:top + H, left:left + W]
lo, hi = np.full((H, W, 3), np.inf, np.float32), np.full((H, W, 3), -np.inf, np.float32)
for p in range(n):
    near = (np.abs(p - k - .5) < 6)
    if near.any():
        a = np.stack([blur(c, 4.) for c in np.moveaxis(np.ascontiguousarray(v.planes[p]) @ fw * un, 2, 0)], 2)[S]
        lo[near] = np.minimum(lo[near], a[near]); hi[near] = np.maximum(hi[near], a[near])
faults = {}
for arm in ('today', 'cure', 'on'):
    a = over(name, np.load(R / 'out' / f'{name}-master-{arm}.npy') * un, w); a = np.stack([blur(np.nan_to_num(c), 4.) for c in np.moveaxis(a, 2, 0)], 2)[S]
    up, dn = a - np.maximum(hi, 0), np.maximum(lo, 0) - a
    faults[arm] = {'light': np.where((up > np.maximum(6, .25 * hi)), up, 0).max(2), 'dark': np.where(dn > np.maximum(6, .25 * lo), dn, 0).max(2), 'smooth': a}
    print(f"{name} {arm:<6} new light in {(faults[arm]['light'] > 0).mean():.3%} of the px, new dark in {(faults[arm]['dark'] > 0).mean():.3%}")
for kind in ('light', 'dark'):
    for base in ('today', 'cure'):
        only = (faults['on'][kind] > 0) & (cv2.dilate((faults[base][kind] > 0).astype(np.uint8), np.ones((9, 9))) == 0)
        c, lab, st, mid = cv2.connectedComponentsWithStats(only.astype(np.uint8)); rows = []
        for q in range(1, c):
            if st[q, 4] >= 60:
                z = lab == q; rows.append((float(faults['on'][kind][z].sum()), st[q, 4], *mid[q], faults['on'][kind][z].max()))
        rows.sort(reverse=True); print(f'{kind}, in `on` and not in {base}: {len(rows)} pieces', '; '.join(f'{int(x) + left + x0},{int(y) + top + y0} {a}px +{m:.0f}DN' for _, a, x, y, m in rows[:14]))
        gone = (faults[base][kind] > 0) & (cv2.dilate((faults['on'][kind] > 0).astype(np.uint8), np.ones((9, 9))) == 0); print(f'      and in {base} not in `on`: {int((cv2.connectedComponentsWithStats(gone.astype(np.uint8))[2][1:, 4] >= 60).sum())} pieces')
