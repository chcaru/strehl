"""What the sharpest shot of a place holds in each colour, and what a picture kept of it. The words and the numbers are those of pass-lines.md.

Up to seven LAYERS are asked side by side: red, green, blue as they are, green and blue with the rows that read a filled blue row laid straight, and those two once more with a wide doubt. A `Drawing` reads every plane twice and
keeps, for each cell and layer, the strength of the sharp pair and its fine detail. `kept(picture)` then asks any picture of that place. Nothing here is fitted on an animal."""
import concurrent.futures
import pathlib

import cv2
import numpy as np

F, HALF = np.float32, np.float16
CELL, REACH, RIM = 16, 8, 8                     # px, planes, px
STRONG, WEAK, RISES, FAR = 4., 1., 3., 12
FULL, BRIGHT, ROUND = 14848, .70, 10            # sensor steps; of full scale; px
GRAIN = (.8, .6, .75), .35                      # judge.GRAIN of the bench, held to it by scene.py: a placed plane's own grain in red, green, blue, of one shot's, and its softness
KINDS = 'alone', 'another depth', 'little green', 'with green'
OUT = 'asked', 'nothing to keep', 'at the rim', 'bright', 'does not rise', "the sensor's"
LAYERS = 'red', 'green', 'blue', 'green, rows laid straight', 'blue, rows laid straight', 'green, straight, wide doubt', 'blue, straight, wide doubt'
OF = 0, 1, 2, 1, 2, 1, 2                        # the colour of each layer
GREEN = 1, 1, 1, 3, 3, 5, 5                     # the layer whose green stands beside it


def blur(v, s):
    r = int(4 * s + .5)
    return cv2.GaussianBlur(v, (2 * r + 1, 2 * r + 1), s, borderType=cv2.BORDER_REPLICATE) if s else v


def fine(v):
    """detail.band of the bench: about 3 to 8 px."""
    return blur(v, 1.) - blur(v, 2.)


def disc(v, r):
    """Under an even disc of radius r px."""
    if r < .3:
        return v
    n = int(np.ceil(r + 1))
    at = (np.arange(8 * (2 * n + 1)) + .5) / 8 - n - .5
    k = cv2.resize(F(at[:, None] ** 2 + at ** 2 <= r * r), (2 * n + 1, 2 * n + 1), interpolation=cv2.INTER_AREA)
    return cv2.filter2D(v, -1, k / k.sum(), borderType=cv2.BORDER_REFLECT)


def steady(a, dark, slope):
    """detail.steady of the bench: light bent so that one shot's noise is 1 everywhere."""
    return F(2 / np.sqrt(slope)) * np.sqrt(np.maximum(a, 0) + F(dark / slope))


def left(soft):
    """The share of white noise, softened first and brought back to 1, that is left in `fine`."""
    dot = np.zeros((61, 61), F)
    dot[30, 30] = 1
    dot = blur(dot, soft)
    return float((fine(dot) ** 2).sum() / (dot ** 2).sum())


def grainy(lot, shape):
    """Made noise of 1 a px, soft as a placed plane's grain is."""
    dot = np.zeros((21, 21), F)
    dot[10, 10] = 1
    return blur(lot.standard_normal(shape, F), GRAIN[1]) / F(np.sqrt((blur(dot, GRAIN[1]) ** 2).sum()))


def cells(v, c=CELL):
    h, w = (n // c for n in v.shape[:2])
    return cv2.resize(np.ascontiguousarray(v[:h * c, :w * c], F), (w, h), interpolation=cv2.INTER_AREA)


def spread(a, c=CELL):
    return np.repeat(np.repeat(a, c, 0), c, 1)


def straight(v, bad, axis):
    """`v` [i, j] with the steps of `axis` that are `bad` put on the straight line between the nearest that are not."""
    if not bad.any():
        return v
    good, n = np.nonzero(~bad)[0], np.nonzero(bad)[0]
    after = np.clip(np.searchsorted(good, n), 0, len(good) - 1)
    a, b = good[np.maximum(after - 1, 0)], good[after]
    a = np.where(a < n, a, b)
    share = F(np.where(b > a, (n - a) / np.maximum(b - a, 1), 0))
    out = v.copy()
    if axis:
        out[:, n] = v[:, a] * (1 - share) + v[:, b] * share
    else:
        out[n] = v[a] * (1 - share)[:, None] + v[b] * share[:, None]
    return out


def model(w):
    """The window's own two numbers of the noise of one shot: written down, or by a straight line through its own variances."""
    if w.about.get('noise'):
        dark, slope = w.about['noise'][1]
        return float(dark), float(slope), 'written in the window'
    told = []
    for k in range(0, len(w.numbers), 10):                      # the variance is that of the mean of two greens, half a shot's
        data = w._read(k)
        light, var = np.maximum(.5 * (data[1] + data[2]), 0)[::5, ::5].ravel(), data[-1][::5, ::5].ravel()
        order = light.argsort()
        low, high = order[:len(order) // 5], order[-len(order) // 5:]
        (a, p), (b, q) = ([np.median(v[part]) for v in (light, var)] for part in (low, high))
        slope = (q - p) / max(b - a, 1e-6)
        told.append((2 * (p - slope * a), 2 * slope))
    dark, slope = np.median(told, 0)
    return float(dark), float(slope), 'by a straight line through its own variances'


class Rest:
    """How a drawn scene lies: at rest, or moving by `step` px a plane; no filled rows, or those that `rows(k)` gives."""
    axis = 0

    def __init__(self, step=(0, 0), rows=None):
        self.step, self.rows = np.array(step, float), rows

    def bad(self, k):
        return self.rows(k) if self.rows else None

    like = bad

    def at(self, k):
        return 1., self.step * k


class Drawing:
    """`read(k)`: placed plane k, [i, j, red green blue] in sensor steps. `noise`: dark and slope of one shot. `lies`: filled.Lies, or Rest. `cell`: px; with 8 only the first three
    layers are asked. `grain`: as GRAIN. `order`: the planes in this order. `also(self, k, light)`: is handed each plane in the second reading, in the order `turn`."""

    def __init__(self, read, n, noise, lies=None, *, cell=CELL, grain=GRAIN, order=None, pictures=True, also=None, turn=None):
        self.n, self.noise, self.cell, self.lies = n, noise, cell, lies or Rest()
        self.grain, self.own = grain, left(grain[1])
        self.order = order = list(range(n)) if order is None else list(order)
        first = read(order[0])
        self.shape, self.layers = first.shape[:2], 3 if cell != CELL or self.lies.bad(0) is None else 7 if hasattr(self.lies, 'loose') else 5
        h, w = self.grid = tuple(s // cell for s in self.shape)
        self.power, self.t = np.zeros((n, h, w, self.layers), HALF), np.zeros((n - 1, h, w, self.layers), HALF)       # over the noise of the layer
        self.light, self.bright = np.zeros((n, h, w, 3), HALF), np.zeros((n, h, w), bool)
        self.unit = np.ones((n, h, w, self.layers), HALF) if self.layers > 3 else None
        self.plain = np.array([grain[0][OF[q]] ** 2 * self.own for q in range(self.layers)], F)
        total, last, before = np.zeros(first.shape, F), None, None
        self.side = concurrent.futures.ThreadPoolExecutor(4)
        with concurrent.futures.ThreadPoolExecutor(1) as pool:
            ahead = pool.submit(read, order[0])
            for q, k in enumerate(order):
                p = ahead.result()
                ahead = pool.submit(read, order[q + 1]) if q + 1 < n else None
                total += p
                unit = self._unit(k)
                f, power, shared = zip(*self.side.map(lambda c: self._one(p, k, c, last), range(self.layers)))
                self.power[q], self.light[q] = np.minimum(np.dstack(power) / unit, 6e4), np.minimum(cells(p, cell), 6e4)
                hot = cv2.dilate(F(p.max(2) > BRIGHT * FULL), np.ones((2 * ROUND + 1,) * 2, np.uint8))
                self.bright[q] = cells(hot, cell) > 0
                if self.unit is not None:
                    self.unit[q] = unit / self.plain
                if q:
                    self.t[q - 1] = np.clip(np.dstack(shared) / np.sqrt(unit * before), -6e4, 6e4)
                last, before = f, unit
        total /= n
        self.average = total
        del f, last, power, shared, first, p, hot                               # a second reading follows, and all of it stays under 2.5 GB
        self._told()
        if pictures:
            self._pictures(read, also, turn)

    def _bad(self, k, c):
        return self.lies.bad(k) if c < 5 else self.lies.loose(k)

    def _layer(self, p, k, c):
        """The fine detail of one layer, [i, j]."""
        v = np.ascontiguousarray(p[..., OF[c]])
        return fine(steady(straight(v, self._bad(k, c), self.lies.axis) if c > 2 else v, *self.noise))

    def _one(self, p, k, c, last):
        """That, its energy by cells, and what it shares with the plane before."""
        f = self._layer(p, k, c)
        return f, cells(f * f, self.cell), None if last is None else cells(f * last[c], self.cell)

    def _unit(self, k):
        """The noise of every layer in `fine`, [i, j, layer], or one number a layer. That of the straight rows is made noise put through the same step."""
        if self.layers == 3:
            return self.plain
        along = self.shape[self.lies.axis]
        if not hasattr(self, '_made'):
            self._made = grainy(np.random.default_rng(7), (along, 2048))
        out = [np.full(self.grid, u, F) for u in self.plain[:3]]
        for c in range(3, self.layers, 2):
            v = cells(fine(straight(self._made, self._bad(k, c), 0)) ** 2, self.cell).mean(1)       # one number for each cell along the axis
            its = np.broadcast_to(v[None] if self.lies.axis else v[:, None], self.grid)
            out += [its * F(self.grain[0][q] ** 2) for q in (1, 2)]
        return np.dstack(out)

    def _told(self):
        i, j = np.indices(self.grid)
        q = np.arange(self.n - 1)[:, None, None]
        self.pair = self.t.argmax(0)
        self.best = np.take_along_axis(self.t, self.pair[None], 0)[0].astype(F)
        two = [np.take_along_axis(self.power, self.pair[None] + d, 0)[0].astype(F) for d in (0, 1)]
        self.sharp = self.pair + (two[1] > two[0])                          # the one of the pair with more detail; what it has, less its noise, is what can be kept
        self.have = np.maximum(np.maximum(*two) - 1, .5)
        r = -(-RIM // self.cell)
        self.edge = np.ones(self.grid, bool)
        self.edge[r:self.grid[0] - r, r:self.grid[1] - r] = False
        self.near, self.floor, self.sensor = (np.zeros((*self.grid, self.layers), F) for _ in range(3))
        self.white, self.white_near = (np.zeros((*self.grid, self.layers), bool) for _ in range(2))
        for c in range(self.layers):
            k = self.pair[..., c]
            its_green = self.t[..., GREEN[c]]                      # straight blue is held against straight green
            with np.errstate(all='ignore'):
                if self.n > 2 * FAR:
                    self.floor[..., c] = np.nan_to_num(np.nanmedian(np.where(np.abs(q - k) > FAR, self.t[..., c], np.nan).astype(F), 0))
            self.near[..., c] = np.where(np.abs(q - k) <= REACH, its_green, -np.inf).max(0)
            self.white[..., c] = self.bright[k, i, j] | self.bright[k + 1, i, j]
            self.white_near[..., c] = (np.where(np.abs(q - k) <= REACH, self.bright[:-1] | self.bright[1:], False)).any(0)
        self.sort()

    def _by_sensor(self, c, here):
        """The median strength at the same place of the sensor, in the planes more than 12 away, for the cells `here`. Not a number where the place moves by less than a cell."""
        size, (h, w) = self.cell, self.grid
        i, j = np.nonzero(here)
        out = np.full(len(i), np.nan, F)
        if self.n <= 2 * FAR or not len(i):
            return out
        lie = [self.lies.at(k) for k in self.order[:-1]]
        scale, off = np.array([s for s, _ in lie]), np.array([o for _, o in lie])
        k0 = self.pair[..., c][here]
        middle = np.stack([i, j], 1) * size + (size - 1) / 2
        place = (middle - off[k0]) / scale[k0][:, None]
        got, far = np.full((self.n - 1, len(i)), np.nan, F), np.zeros(len(i))
        for k in range(self.n - 1):
            at = place * scale[k] + off[k]
            away = np.abs(k - k0) > FAR
            far = np.maximum(far, np.where(away, np.abs(at - middle).max(1), 0))
            low, high = np.floor((at - size / 2 + .5) / size).astype(int), np.floor((at + size / 2 - .5) / size).astype(int)
            inside = away & (low >= 0).all(1) & (high[:, 0] < h) & (high[:, 1] < w)
            if inside.any():
                a, b = low[inside], high[inside]
                got[k, inside] = np.maximum.reduce([self.t[k, y[:, 0], x[:, 1], c] for y in (a, b) for x in (a, b)])
        enough = np.isfinite(got).sum(0) >= FAR
        out[enough] = np.nanmedian(got[:, enough], 0)
        out[far < size] = np.nan
        return out

    def sort(self, strong=STRONG):
        """`kinds`: 0 to 3 as KINDS, -1 where not asked; `why`: as OUT; both [i, j, layer]. For the layers of green the kind is 3 where it is a control."""
        self.kinds, self.why = np.full((*self.grid, self.layers), -1, np.int8), np.ones((*self.grid, self.layers), np.int8)
        for c in range(self.layers):
            best, green = self.best[..., c], self.best[..., GREEN[c]]
            kind = np.select([(self.near[..., c] < WEAK) & (green < STRONG), self.near[..., c] < WEAK, self.near[..., c] < STRONG], [0, 1, 2], 3)
            if OF[c] == 1:
                kind[:] = 3
            why = np.select([self.edge, best < strong, self.white[..., c] | (kind < 2) & self.white_near[..., c], best < RISES * self.floor[..., c]], [2, 1, 3, 4], 0)
            here = why == 0
            fixed = self._by_sensor(c, here)
            why[here] = np.where(fixed > best[here] / 3, 5, 0)
            self.why[..., c] = why
            self.kinds[..., c] = np.where((why == 0) | (why == 5), kind, -1)      # the sensor's are known by `why`: "with them put back" needs their kind
        self.asked = self.why == 0
        return self.kinds

    def _pictures(self, read, also, turn):
        """The second reading: the fine detail of the sharp shot, `ref` for each layer at its own, `home` for the three colours at green's."""
        self.ref, self.home = np.zeros((*self.shape, self.layers), F), np.zeros((*self.shape, 3), F)
        used = set(np.unique(self.sharp).tolist())
        for k in (range(self.n) if turn is None else turn):
            if k not in used and also is None:
                continue
            p = read(k)
            if k in used:
                f = self.side.map(lambda c: self._layer(p, k, c), range(self.layers))
                for c, its in enumerate(f):
                    self._lay(self.ref, c, its, self.sharp[..., c] == k)
                    if c < 3:
                        self._lay(self.home, c, its, self.sharp[..., 1] == k)
            if also is not None:
                also(self, k, p)

    def _lay(self, to, c, f, here):
        n = self.cell
        for i, j in np.argwhere(here).tolist():
            cut = np.s_[i * n:i * n + n, j * n:j * n + n]
            to[cut][..., c] = f[cut]

    def bent(self, picture, both=True):
        """The fine detail of a picture in every layer. The rows that are laid straight in a cell's sharp shot are laid straight in the picture too, the very same laid rows;
        `both=False` leaves the picture as it is there, which is the way that must fail."""
        p = np.asarray(picture, F)
        out = np.zeros((*self.shape, self.layers), F)
        for c in range(3):
            out[..., c] = fine(steady(np.ascontiguousarray(p[..., c]), *self.noise))
        for c in range(3, self.layers):
            if not both:
                out[..., c] = out[..., OF[c]]
                continue
            v = np.ascontiguousarray(p[..., OF[c]])
            its = np.unique(self.sharp[..., c]).tolist()
            work = lambda k: fine(steady(straight(v, self._bad(k, c), self.lies.axis), *self.noise))
            for part in range(0, len(its), 3):                                  # three at a time: under 2.5 GB
                with concurrent.futures.ThreadPoolExecutor(3) as pool:
                    for k, f in zip(its[part:part + 3], pool.map(work, its[part:part + 3])):
                        self._lay(out, c, f, self.sharp[..., c] == k)
        return out

    def times(self, picture, both=True):
        """The slope's upper part, over the noise: [i, j, layer]. Over `have` it is what a cell kept."""
        its = self.plain if self.unit is None else np.take_along_axis(self.unit, self.sharp[None], 0)[0].astype(F) * self.plain
        b = self.bent(picture, both)
        return np.dstack([cells(b[..., c] * self.ref[..., c], self.cell) for c in range(self.layers)]) / its

    def over(self, up, where):
        """(all together, the median cell, how many) over a mask [i, j, layer]."""
        n = int(where.sum())
        return (float(up[where].sum() / self.have[where].sum()), float(np.median(up[where] / self.have[where])), n) if n else (np.nan, np.nan, 0)

    def fringe(self, picture, where):
        """What is left of red less green and of blue less green, in the fine detail, against green's own sharp pair, root mean square over the cells `where`."""
        d = self.bent(picture)[..., :3] - self.home
        return [float(np.sqrt(cells((d[..., c] - d[..., 1]) ** 2, self.cell)[where].mean())) for c in (0, 2)]

    def unshared(self, slope=1.):
        """[band of light, layer]: the energy that a sharp pair of neighbours does not share, over the noise, in cells with no colour at 4: 1 if the noise is right. The bands are the
        darkest third of that colour's light, the middle and the brightest third under .70. `slope`: the noise's slope told so many times its own, the input that must fail."""
        plain, out = (self.best[..., :3] < STRONG).all(2) & ~self.edge, np.full((3, self.layers), np.nan)
        for c in range(self.layers):
            told = [[], []]
            for k in range(0, self.n - 1, 7):
                here = plain & ~self.bright[k] & ~self.bright[k + 1]
                light = self.light[k, ..., OF[c]][here].astype(F)
                half = .5 * (self.power[k, ..., c].astype(F) + self.power[k + 1, ..., c]) - self.t[k, ..., c]
                told[0].append(light)
                told[1].append(half[here] * (self.noise[0] + self.noise[1] * light) / (self.noise[0] + slope * self.noise[1] * light))
            light, half = (np.concatenate(v) for v in told)
            if len(light) > 30:
                band = np.digitize(light, np.percentile(light, (100 / 3, 200 / 3)))
                out[:, c] = [np.median(half[band == b]) if (band == b).any() else np.nan for b in range(3)]
        return out

    def wide(self, c, where):
        """For the cells `where`: in how many planes `t` is over half of its best."""
        return (self.t[..., c][:, where] > .5 * self.best[..., c][where]).sum(0)


KEEP = 'n noise cell shape layers grid power light bright t unit plain average ref home'.split()


def save(d, file):
    np.savez(file, **{k: getattr(d, k) for k in KEEP if getattr(d, k, None) is not None})


def load(file, lies, pictures=True):
    d = Drawing.__new__(Drawing)
    with np.load(pathlib.Path(file)) as z:
        for k in KEEP:
            setattr(d, k, z[k] if k in z.files and (pictures or k not in ("average", "ref", "home")) else None)
    d.order = list(range(int(d.n)))
    d.n, d.cell, d.layers, d.noise, d.shape, d.grid, d.lies = int(d.n), int(d.cell), int(d.layers), tuple(d.noise), tuple(d.shape), tuple(d.grid), lies
    d._told()
    return d
