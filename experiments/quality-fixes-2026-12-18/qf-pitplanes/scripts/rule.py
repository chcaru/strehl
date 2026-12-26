"""The rule for a pit's planes, the judge, the mask and the lot. FIXED BEFORE ANY FOLD OF A CHOSEN RANGE. Reads single shots only (through.py's numbers and planes of a kept
window): no merge, no depth map and no eye has a say.

    python -B rule.py <window> six|lot <how many> <seed>      leaves data/pits-<window>-<six|lot>.json
"""
from common import *
from scipy import ndimage as nd
C, R, H = 16, 40, 4                       # a cell; a pit's radius, px; planes to each side
SIX = {(4137,4517):140,(3960,4561):142,(3889,5698):142,(3950,3940):142,(4500,4720):126,(4190,5240):138}
APART, INSIDE = 96, 520                   # px between two pits of the lot; from a cut edge of what was kept


def evidence(n):
    """THE PLANE. In each cell of 16 px: the plane whose shot is most like the shots before and behind it, in detail of 0.8 to 2.5 px. Two shots share no noise; the rings of
    a blurred glint grow from plane to plane, and so agree less. FLOOR: that likeness is 0.9 or more; the cell is there within a quarter of the darkest it ever is, and over
    20 DN; a glint's light sweeps over it (twice as light within 30 planes); its detail of 1 to 2 px is 3 times the noise."""
    z = np.load(D / f'through-{n}.npz'); L, s, p = z['light'], z['shared'], z['power']; N = len(L)
    al = np.zeros_like(L); al[:-1] = s[:-1] / np.sqrt(np.maximum(p[:-1] * p[1:], 1e-12)); a = np.zeros_like(L); a[1:-1] = (al[:-2] + al[1:-1]) / 2
    k = a.argmax(0); I, J = np.indices(k.shape); at = L[k, I, J]
    around = np.where(np.abs(np.arange(N)[:, None, None] - k) <= 30, L, 0).max(0)
    floor = (a.max(0) >= .9) & (at <= 1.25 * np.maximum(L.min(0), 5)) & (around >= 2 * at) & (at > 20) & (z['fine'][k, I, J] >= 3)
    return dict(k=k, like=a.max(0), light=at, floor=floor, fine=z['fine'][k, I, J], corner=z['corner'], numbers=z['numbers'])


def disc(e, x, y):
    ny, nx = e['k'].shape; ys, xs = e['corner'][1] + C * np.arange(ny) + C // 2, e['corner'][0] + C * np.arange(nx) + C // 2
    return np.hypot(ys[:, None] - y, xs[None] - x) <= R


def planes_of(e, x, y):
    """THE RANGE: the planes of the disc's floor cells, from their 10th to their 90th hundredth, and 4 more to each side. 4 is where a floor shot still has 0.87 of the likeness and
    0.6 of the drawing of the shot at its plane (explore2.py, 40 floors by lot). None where under 8 of the disc's cells are floor."""
    f = disc(e, x, y) & e['floor']
    if f.sum() < 8: return None
    a, b = np.percentile(e['k'][f], [10, 90]); return max(0, int(round(a)) - H), min(len(e['numbers']) - 1, int(round(b)) + H), int(round(np.median(e['k'][f]))), int(f.sum())


def mask_of(w, e, x, y, lo, hi, mid, get):
    """THE MASK, over 2M x 2M px round the pit. Floor px: in the disc; under 4 times the floor's middle light in the mean of the three shots round the middle plane; 4 px off all that is
    brighter; in no cell that names, at a likeness of 0.9, a plane over 6 off the range. Then softened by a blur of 5 px. Second: the hard floor px (for the figures)."""
    M = R + 24; x0, y0 = w.where(0, 0)
    yy, xx = np.mgrid[y - M:y + M, x - M:x + M]; inside = np.hypot(yy - y, xx - x) <= R
    rows, cols = np.clip(np.arange(y - y0 - M, y - y0 + M), 0, w.shape[0] - 1), np.clip(np.arange(x - x0 - M, x - x0 + M), 0, w.shape[1] - 1)
    g = np.mean([get(q)[0] for q in (mid - 1, mid, mid + 1)], 0)
    f = disc(e, x, y) & e['floor']; dark = float(np.median(e['light'][f]))
    off = nd.binary_dilation(blur(g, 1.) >= 4 * dark, iterations=4)
    ci, cj = np.clip(rows // C, 0, e['k'].shape[0] - 1), np.clip(cols // C, 0, e['k'].shape[1] - 1)
    other = ((e['k'] < lo - 6) | (e['k'] > hi + 6)) & (e['like'] >= .9)
    hard = inside & ~off & ~other[np.ix_(ci, cj)]
    return blur(hard.astype('f4'), 5.), hard, dark


def judge_of(w, hard, x, y, near, get):
    """THE JUDGE'S PLANE, by another measure: of the planes within 40 of `near` at which the hard floor px are, at their middle, under 1.25 times their darkest, the one with the most
    of the finest detail: the spread of detail of 1 to 2 px over the noise that the engine's model gives. One shot at a time, no neighbour asked. The figures' fold leaves this plane out.
    Two forms before this one failed, both seen before any fold: detail of 2 to 8 px over the light, with the light under 1.5 and then 1.25 times its darkest. Both took the
    blurred rim of a glint, 4 to 15 planes off, at some places. Rings are coarse: they are not in the finest detail."""
    q = list(range(max(0, near - 40), min(len(w.numbers), near + 41))); light, spread = [], []
    for k in q:
        g, v = get(k); f = (blur(g, .6) - blur(g, 1.2))[hard]
        light.append(np.median(g[hard])); spread.append(np.median(np.abs(f)) / np.sqrt(np.median(v[hard])))
    light, spread = np.array(light), np.array(spread); ok = light <= 1.25 * light.min()
    return q[int(np.where(ok, spread, -1).argmax())]


def lot(e, w, many, seed):
    """THE LOT: floor cells in an order drawn by `seed`; one is taken where it has a range, lies 520 px or more inside what was kept, and 96 px from those taken before and from the six."""
    c = np.argwhere(e['floor']); c = c[np.random.default_rng(seed).permutation(len(c))]; out = []; x0, y0 = e['corner']; h, wd = w.shape
    for i, j in c:
        x, y = int(x0 + C * j + C // 2), int(y0 + C * i + C // 2)
        if min(x - x0, y - y0, x0 + wd - x, y0 + h - y) < INSIDE or any(np.hypot(x - a, y - b) < APART for a, b in [*out, *SIX]) or planes_of(e, x, y) is None: continue
        out.append((x, y))
        if len(out) == many: break
    return out


def all_pits(e):
    """How many the rule would reach in a window: discs taken greedily in reading order, 96 px apart, no matter how near the edge."""
    out = []; x0, y0 = e['corner']
    for i, j in np.argwhere(e['floor']):
        x, y = int(x0 + C * j + C // 2), int(y0 + C * i + C // 2)
        if all(np.hypot(x - a, y - b) >= APART for a, b in out) and planes_of(e, x, y): out.append((x, y))
    return out


if __name__ == '__main__':
    n, what = sys.argv[1:3]; w, e = win(n), evidence(n)
    x0, y0 = w.where(0, 0)
    places = [p for p in SIX if x0 < p[0] < x0 + w.shape[1] and y0 < p[1] < y0 + w.shape[0]] if what == 'six' else lot(e, w, int(sys.argv[3]), int(sys.argv[4]))
    print(n, 'floor cells', int(e['floor'].sum()), 'of', e['k'].size, '; pits in reading order', len(all_pits(e))); out = []
    ranged = {(x, y): planes_of(e, x, y) for x, y in places}; M = R + 24; near = {}
    for q, r in ranged.items():
        if r: [near.setdefault(k, []).append(q) for k in range(max(0, r[2] - 40), min(len(w.numbers), r[2] + 41))]
    kept = {}
    for k in sorted(near):
        a, v = w._both(k)
        for x, y in near[k]:
            t = np.ix_(np.clip(np.arange(y - y0 - M, y - y0 + M), 0, w.shape[0] - 1), np.clip(np.arange(x - x0 - M, x - x0 + M), 0, w.shape[1] - 1)); kept[x, y, k] = np.asarray(a[..., 1])[t], np.asarray(v)[t]
    for x, y in places:
        r = ranged[x, y]
        if r is None: print(x, y, 'NO RANGE: under 8 floor cells'); out.append(dict(x=x, y=y, range=None)); continue
        lo, hi, mid, cells_ = r; get = lambda k: kept[x, y, k]
        soft, hard, dark = mask_of(w, e, x, y, lo, hi, mid, get); j = judge_of(w, hard, x, y, mid, get)
        np.savez(D / f'mask-{n}-{x}-{y}.npz', soft=soft, hard=hard)
        out.append(dict(x=x, y=y, range=[lo, hi], middle=mid, floor_cells=cells_, dark=round(dark, 1), judge=j, hard_px=int(hard.sum())))
        print(x, y, 'range', lo, 'to', hi, 'middle', mid, 'floor cells', cells_, 'dark', round(dark), 'judge', j, 'px', int(hard.sum()), f'eye {SIX[x, y]}' if (x, y) in SIX else '', flush=True)
    (D / f'pits-{n}-{what}.json').write_text(json.dumps(out, indent=1))
