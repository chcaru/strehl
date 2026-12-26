"""Several captures of one subject, laid on each other: `S = stack(['harsh', 'crossed'], name='two lights')`.

S begins as the first. `S.passes[1]` is the other, a photograph of its own with its own settings, and `S.passes[1].fit` how
it lies on the first: a shift, a stretch and a turn, measured from the fine structure of both and never assumed.
"""
import cv2
import numpy as np

from . import photograph as ph

MOST = .5                                           # pixels: what a fit may leave over at its blocks, root mean square
BLOCKS, SHARE = 6, .5                               # places that agree: so many at the least, and so many of those with structure
AGREE = .06                                         # of a block's phase correlation: noise against noise stays under it


class NoFit(ValueError):
    """Two pictures that could not be laid on each other, and why."""


class Fit:
    """How another capture lies on the first. `shift` in pixels at the middle, `turn` in degrees and `scale` against the first;
    `left` is what the fit leaves over at its `blocks` places, in pixels, root mean square. `to(x, y)` gives the place of the
    other picture that shows what lies at x, y of the first."""

    def __init__(self, shift, by_x, by_y, middle, blocks=0, left=0.0):
        self.shift, self.by_x, self.by_y, self.middle = (tuple(float(v) for v in w) for w in (shift, by_x, by_y, middle))
        self.blocks, self.left = blocks, left

    def to(self, x, y):
        dx, dy = (x - self.middle[0]) / 1000, (y - self.middle[1]) / 1000
        return tuple(v + s + a * dx + b * dy for v, s, a, b in zip((x, y), self.shift, self.by_x, self.by_y))

    @property
    def turn(self):
        return float(np.degrees((self.by_x[1] - self.by_y[0]) / 2000))

    @property
    def scale(self):
        return 1 + (self.by_x[0] + self.by_y[1]) / 2000

    @property
    def note(self):
        return {'shift': self.shift, 'by_x': self.by_x, 'by_y': self.by_y, 'middle': self.middle, 'blocks': self.blocks,
                'left': self.left}

    def __repr__(self):
        return (f'moved by {self.shift[0]:+.1f}, {self.shift[1]:+.1f} px at the middle, turned by {self.turn:+.3f} degrees, '
                f'{100 * (self.scale - 1):+.3f} % larger; {self.blocks} places agree within {self.left:.2f} px')


SAME = Fit((0, 0), (0, 0), (0, 0), (0, 0))


def _fine(light, small=1):
    """The fine structure of the light, about 3 to 12 pixels, as the eye would see it: in stops."""
    v = np.log2(np.maximum(np.asarray(light, np.float32).mean(-1), 0) + 4e-4)
    return cv2.GaussianBlur(v, (0, 0), 1.5) - cv2.GaussianBlur(v, (0, 0), 8 / small)


def fit(S, other):
    """How `other`, a photograph, lies on S. Measured once for each pair of masters and written down."""
    if other is S or ph.fingerprint(S.master) == ph.fingerprint(other.master):
        return SAME
    note = S.folder / 'fits' / (ph.digest(ph.fingerprint(S.master), ph.fingerprint(other.master), S.turn, other.turn, 1) + '.json')
    known = ph.read(note)
    if known is None:
        known = _measured(S.light, other.light, (S, other)).note
        ph.write(note, known)
        print(f'  passes: {other.name} lies on {S.name}: {Fit(**known)}')
    return Fit(**known)


def _measured(a, b, whose=None):
    names = [getattr(w, 'name', w) for w in whose or ('the first', 'the other')]
    (h, w), (bh, bw) = a.shape[:2], b.shape[:2]
    wrong = lambda why: NoFit(f'{names[1]} could not be laid on {names[0]}: {why}. Both must show one subject that did not move, '
                              'the same way up (.turn). If they do, lay them yourself and hand the array to layer(S, light)')
    if min(h, w, bh, bw) < 128:
        raise wrong('a picture is smaller than 128 px')
    # Coarse first: a small copy of both, for a shift that is wider than a block.
    k = max(1, int(np.ceil(max(h, w, bh, bw) / 1024)))
    small = [np.zeros((max(h, bh) // k, max(w, bw) // k), np.float32) for _ in 'ab']
    for out, m in zip(small, (a, b)):
        q = _fine(cv2.resize(np.array(m[:m.shape[0] // k * k, :m.shape[1] // k * k], np.float32), None, fx=1 / k, fy=1 / k,
                             interpolation=cv2.INTER_AREA))
        out[:q.shape[0], :q.shape[1]] = q
    (dx, dy), _ = cv2.phaseCorrelate(*small, cv2.createHanningWindow(small[0].shape[::-1], cv2.CV_32F))
    now = Fit((dx * k, dy * k), (0, 0), (0, 0), (w / 2, h / 2))
    n = int(2 ** np.clip(np.floor(np.log2(min(h, w) / 4)), 6, 9))
    window = cv2.createHanningWindow((n, n), cv2.CV_32F)
    for turn in range(9):
        rows = []
        for y in range(0, h - n + 1, n // 2):
            for x in range(0, w - n + 1, n // 2):
                # The other is laid by what is known so far, so what is left to find is near 0: there it is found best.
                there = laid(lambda r: b[r[1]:r[1] + r[3], r[0]:r[0] + r[2]], (bw, bh), now, (x, y, n, n))
                if not np.isfinite(there).all():
                    continue
                p, q = _fine(a[y:y + n, x:x + n]), _fine(there)
                (sx, sy), sure = cv2.phaseCorrelate(p, q, window)
                if turn:                            # of a part of a pixel it tells up to twice as much: 0.3 came out as 0.6
                    sx, sy = sx / 2, sy / 2
                at = now.to(x + n / 2, y + n / 2)
                rows.append((x + n / 2, y + n / 2, at[0] - x - n / 2 + sx, at[1] - y - n / 2 + sy, sure, min(p.std(), q.std())))
        if len(rows) < BLOCKS:
            raise wrong('they hardly overlap')
        r = np.array(rows)
        keep = (r[:, 4] > max(AGREE, np.percentile(r[:, 4], 30))) & (r[:, 5] > 1e-3)
        most, weight = keep.sum(), r[:, 4:5]
        base = np.c_[np.ones(len(r)), (r[:, 0] - w / 2) / 1000, (r[:, 1] - h / 2) / 1000]
        for limit in (8, 4, 2, 1):                  # a plain fit, and again without what lies far from it
            if keep.sum() < BLOCKS:
                raise wrong(f'only {int(keep.sum())} places of {len(r)} show the same structure in both')
            at = np.median(r[keep, 2:4], 0) if limit == 8 else base @ of
            keep &= np.hypot(*(r[:, 2:4] - at).T) < limit
            if keep.sum() < max(BLOCKS, SHARE * most):
                raise wrong(f'only {int(keep.sum())} places of {int(most)} with structure agree on one place for it')
            of = np.linalg.lstsq(base[keep] * weight[keep], r[keep, 2:4] * weight[keep], rcond=None)[0]
        over = r[keep, 2:4] - base[keep] @ of
        left, before = float(np.sqrt((over ** 2).mean())), now
        now = Fit(of[0], of[1], of[2], (w / 2, h / 2), int(keep.sum()), round(left, 4))
        corners = [np.hypot(*np.subtract(now.to(x, y), before.to(x, y))) for x in (0, w) for y in (0, h)]
        if max(corners) < .01:
            break
    if left > MOST:
        raise wrong(f'a shift, a stretch and a turn leave {left:.2f} px over at {now.blocks} places, and {MOST} is the most')
    return now


def laid(source, size, fit, rect):
    """The other picture at a rectangle of the first: one cubic resampling. `source(rect)` gives its pixels, `size` is its
    width and height. What it does not show is not a number."""
    x, y, w, h = rect
    if fit is SAME:
        W, H = size
        out = np.full((h, w, 3), np.nan, np.float32)
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
        if x1 > x0 and y1 > y0:
            out[y0 - y:y1 - y, x0 - x:x1 - x] = source((x0, y0, x1 - x0, y1 - y0))
        return out
    corners = np.array([fit.to(a, b) for a in (x, x + w) for b in (y, y + h)])
    x0, y0 = np.maximum(np.floor(corners.min(0)).astype(int) - 3, 0)
    x1, y1 = np.minimum(np.ceil(corners.max(0)).astype(int) + 4, size)
    if x1 - x0 < 4 or y1 - y0 < 4:
        return np.full((h, w, 3), np.nan, np.float32)
    part = np.ascontiguousarray(source((int(x0), int(y0), int(x1 - x0), int(y1 - y0))), np.float32)
    # Pixel middles: x + .5 of the first is `to` of the other, and index i of an array is the place i + .5.
    o, i, j = (np.array(fit.to(*p)) for p in ((x + .5, y + .5), (x + 1.5, y + .5), (x + .5, y + 1.5)))
    M = np.c_[i - o, j - o, o - .5 - (x0, y0)]
    turned = cv2.warpAffine(part, M, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    gy, gx = np.mgrid[:h, :w].astype(np.float32)
    u, v = (M[k, 0] * gx + M[k, 1] * gy + M[k, 2] + (x0, y0)[k] for k in (0, 1))
    turned[(u < 0) | (v < 0) | (u > size[0] - 1) | (v > size[1] - 1)] = np.nan
    return turned


# ---- the mix ----

REACH = 120                                         # pixels round a place that the finer mix looks at: 4 sigma of 12 and of 14
_Y = np.array([.2126, .7152, .0722], np.float32)
_blur = lambda m, s: cv2.GaussianBlur(m, (0, 0), s, borderType=cv2.BORDER_REPLICATE)


def _step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _linear(v):
    return np.where(v <= .04045, v / 12.92, (np.maximum(v, .04045) / 1.055 + .055 / 1.055) ** 2.4).astype(np.float32)


def _coded(v):
    return np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, .0031308) ** (1 / 2.4) - .055).astype(np.float32)


def mixed(a, b, share, detail, coded):
    """Two pictures of one place in one. `share`, 0 to 1, is how much of the broad light comes from `b`.

    'finer': lightness in three layers, over 12 px, 3 to 12 px and under 3 px. The first goes by `share`; each of the two finer
    ones comes from the picture that shows more of it round the place, but from `b` at least as much as `share` says. A hair
    or a pit brings its own colour. 'below': both finer ones stay those of `a`."""
    hole = ~np.isfinite(b).all(-1)
    b = np.where(hole[..., None], a, b)
    if coded:
        a, b = _linear(a), _linear(b)
    La, Lb = (_lightness(m @ _Y) for m in (a, b))
    base = _blur(La, 12) * (1 - share) + _blur(Lb, 12) * share
    colour = share.copy()
    for low, high, bias in ((3, 12, .25), (0, 3, 0.)):
        da, db = ((_blur(m, low) if low else m) - _blur(m, high) for m in (La, Lb))
        if detail == 'finer':
            ra, rb = (np.sqrt(np.maximum(_blur(d * d, 14), 0)) for d in (da, db))
            s = np.maximum(_step(np.log2((rb + .3) / (ra + .3)) + bias, -.5, .5), share)
        else:
            s = np.zeros_like(share)
        base += da * (1 - s) + db * s
        colour = np.maximum(colour, s * _step(np.abs(db) - np.abs(da), 1.5, 7))
    light = _luminance(base)
    out = a * (1 - colour[..., None]) + b * colour[..., None]
    own = out @ _Y
    # A colour is scaled to its lightness; where there is hardly any light it is grey.
    sure = _step(own, 1e-5, 1e-4)[..., None]
    out = sure * out * (light / np.maximum(own, 1e-5))[..., None] + (1 - sure) * light[..., None]
    out[hole] = np.nan
    return _coded(np.clip(out, 0, 1)) if coded else out.astype(np.float32)


def _lightness(y):
    return np.where(y > .008856, 116 * np.cbrt(np.maximum(y, .008856)) - 16, 903.3 * y).astype(np.float32)


def _luminance(l):
    return np.where(l > 8, ((np.maximum(l, 8) + 16) / 116) ** 3, l / 903.3).astype(np.float32)
