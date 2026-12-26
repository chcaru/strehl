"""Question 5: how wide the loss is, and which places are looked at. THE RULE, written and committed before any place was seen.

Squares of 32 px on the reviewer's grid (wiped.py), their middle 512 px or more inside every side of the kept window. Green light.
REAL DRAWING. The reviewer took the plane with most detail of 1 to 4 px, and that also counts the edge of blurred light. Here the detail is
that of `lost` (1 to 2 px, in light bent so that the noise is 1 everywhere), and a square must pass three tests:
  1. at its best plane the robust scale of that detail is over 4 times the noise that is left in the band;
  2. it is in focus there and not elsewhere: 10 planes before and 10 planes behind, the scale is under half. Blurred light changes slowly;
  3. the best plane and a neighbour show the same detail: likeness 0.8 or more.
Must-fail control: the same tests with the best plane and 12 to each side of it taken away. What is left there is blurred light (or a second
surface), so the share of squares that still pass is the measure's error, and is printed.
LOST: the merge holds under half of the best plane's own pattern, 1 to 4 px (slope); BADLY LOST: under a quarter, the reviewer's line.
BACK: fine structure 0.8 or more of the plane's (robust scale, 1 to 4 px) and likeness 0.8 or more.
TWELVE PLACES a subject: six drawn by lot from the lost squares and six from all real squares, seed 2512, none within 96 px of another.
    python -B places.py <subject>      writes out/<subject>/squares.npz and places.json; prints counts only"""
import json
from common import *                                                            # first: it sets the thread limit before numpy
import cv2

Z, IN, FAR, GAP = 32, 512, 10, 96
gb = lambda a, s: cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REPLICATE)
steady = lambda g: (2 / np.sqrt(SLOPE) * np.sqrt(np.maximum(g, 0) + NOISE2 / SLOPE)).astype('f4')
narrow = lambda g: (lambda s: gb(s, 1.) - gb(s, 2.))(steady(g))
wide_band = lambda g: gb(g, 1.) - gb(g, 4.)
_n = np.random.default_rng(2).standard_normal((512, 512), 'f4')
LEFT = float((gb(_n, 1.) - gb(_n, 2.))[50:-50, 50:-50].std())


class Squares:
    def __init__(self, name):
        self.w = opened(name).wide
        self.x0, self.y0, self.W, self.H = corner(self.w)
        self.ny, self.nx = self.H // Z, self.W // Z
        cx, cy = np.meshgrid(np.arange(self.nx) * Z + Z // 2, np.arange(self.ny) * Z + Z // 2)
        self.x, self.y = cx + self.x0, cy + self.y0
        self.inside = np.minimum.reduce([cx, cy, self.W - cx, self.H - cy]) >= IN

    def cells(self, a):
        return a[:self.ny * Z, :self.nx * Z].reshape(self.ny, Z, self.nx, Z).swapaxes(1, 2).reshape(self.ny, self.nx, -1)

    def green(self, k):
        d = self.w._read(k)
        g = np.empty((2 * d.shape[1], 2 * d.shape[2]), 'f4')
        for s, (dx, dy, c) in enumerate(self.w.about['sites']):
            if c == 1:
                g[dy::2, dx::2] = d[s]
        return np.ascontiguousarray(np.rot90(g))


scale = lambda b: 1.48 * np.median(np.abs(b), -1)


def like(a, b):
    a, b = a - a.mean(-1, keepdims=True), b - b.mean(-1, keepdims=True)
    return (a * b).sum(-1) / np.sqrt(np.maximum((a * a).sum(-1) * (b * b).sum(-1), 1e-12))


def slope(a, ref):
    a, ref = a - a.mean(-1, keepdims=True), ref - ref.mean(-1, keepdims=True)
    return (a * ref).sum(-1) / np.maximum((ref * ref).sum(-1), 1e-12)


def judge(f, c, taken=None):
    """Best plane and whether the square is real, of f [plane, square] (scale over noise) and c (likeness of planes k and k + 1)."""
    n = len(f)
    g = f.copy()
    if taken is not None:
        k = np.arange(n)[:, None, None]
        g[np.abs(k - taken) <= 12] = 0
    best = g.argmax(0)
    at = lambda a, k: np.take_along_axis(a, np.clip(k, 0, len(a) - 1)[None], 0)[0]
    top = at(g, best)
    near = np.maximum(at(c, np.minimum(best, n - 2)), at(c, np.maximum(best - 1, 0)))
    before, behind = (np.where((best + d >= 0) & (best + d < n), at(f, best + d), 0) for d in (-FAR, FAR))
    return best, (top > 4) & (before < .5 * top) & (behind < .5 * top) & (near >= .8), top


if __name__ == '__main__':
    name = sys.argv[1]
    q = Squares(name)
    n = len(q.w.frames)
    f, c, light, last = np.zeros((n, q.ny, q.nx), 'f4'), np.zeros((n - 1, q.ny, q.nx), 'f4'), np.zeros((n, q.ny, q.nx), 'f4'), None
    for k in range(n):
        g = q.green(k)
        b = q.cells(narrow(g))
        f[k], light[k] = scale(b) / LEFT, np.median(q.cells(g), -1)
        if last is not None:
            c[k - 1] = like(b, last)
        last = b
    best, real, top = judge(f, c)
    _, fooled, _ = judge(f, c, best)
    e = q.inside
    print('%s: %d squares inside; real drawing in %d (%.0f %%); the must-fail control passes %d (%.1f %% of all)' % (name, e.sum(), (real & e).sum(), 100 * (real & e).sum() / e.sum(), (fooled & e).sum(), 100 * (fooled & e).sum() / e.sum()))
    ref = np.zeros((q.ny, q.nx, Z * Z), 'f4')
    for k in np.unique(best):
        b = q.cells(wide_band(q.green(int(k))))
        ref[best == k] = b[best == k]
    whole = np.ascontiguousarray(q.w.whole[..., 1])
    b = q.cells(wide_band(whole))
    held_, alike = slope(b, ref), like(b, ref)
    share = scale(b) / np.maximum(scale(ref), 1e-6)
    r = real & e
    lost = r & (held_ < .5)
    print('  of the real squares: middle slope %.2f; lost (under half) %d (%.1f %%); badly lost (under a quarter) %d (%.1f %%)' % (np.median(held_[r]), lost.sum(), 100 * lost.sum() / r.sum(), (r & (held_ < .25)).sum(), 100 * (r & (held_ < .25)).sum() / r.sum()))
    f_ = G / 'out' / name
    f_.mkdir(parents=True, exist_ok=True)
    np.savez(f_ / 'squares.npz', best=best, real=real, fooled=fooled, top=top, slope=held_, alike=alike, share=share, inside=e, x=q.x, y=q.y, ref=ref, light=light, f=f)
    rng, got = np.random.default_rng(2512), []
    for pool, many, why in ((lost, 6, 'lost'), (r, 6, 'any')):
        taken = 0
        for i, j in rng.permutation(np.argwhere(pool)):
            if taken < many and all(np.hypot(q.x[i, j] - g['x'], q.y[i, j] - g['y']) >= GAP for g in got):
                got.append(dict(x=int(q.x[i, j]), y=int(q.y[i, j]), i=int(i), j=int(j), pool=why, plane=int(q.w.numbers[best[i, j]])))
                taken += 1
    (f_ / 'places.json').write_text(json.dumps(got, indent=1))
    print('  drawn:', ' '.join('%d,%d(%s)' % (g['x'], g['y'], g['pool']) for g in got))
