"""The merge of an opened place once more, in numpy, so that one step of it can be replaced by a function.

Read from crates/strehl-core/src/pyramid.rs, pyramid-relative-evidence.rs and evidence-slots.rs, operation
by operation and in their order, so that rounding falls the same way. Every array in here lies as the file
lies, on the merge's grid; what a caller is given stands upright. The engine's fold is the judge: `replay`
measures its own distance from it before it hands anything out."""
import collections
import concurrent.futures
import functools

import numpy as np

from . import _filled_with, _whose
from .help import call

F = np.float32
SLOTS = ((0, 6, 8, 10), (4, 1, 2, 11), (5, 7, 9, 3))            # a colour's four sites: (0,0) (1,0) (0,1) (1,1)
PAIR = (1, 2)                                                    # the two greens of a stack of single shots
GATE, SNR, SCALE, MOST_POWER = 2.0, 64.0, 65536.0, 8.0
WIDE = 7                                                         # radius of the gate's wide test, samples
HAZE = 'STREHL_PYRAMID_COARSE_EVIDENCE'
FINEST = 2                                                       # the first size that the haze switch acts on
THREADS = 6
MOST_GB, LEAVE_GB = 8.0, 10.0                                    # what a session may hold, and what must stay free
# The line: over it the replay is not believed. In sensor steps, over the values of the place.
NEAR, FAR = 0.02, 0.5


# ---- the pyramid's operators, on the last two axes -----------------------------------------------

def _shrink(a, axis):
    n = a.shape[axis]
    p = np.pad(a, [(2, 2) if q == axis % a.ndim else (0, 0) for q in range(a.ndim)], 'edge')
    cut = [slice(None)] * a.ndim
    out = None
    for t, k in enumerate((1 / 16, 4 / 16, 6 / 16, 4 / 16, 1 / 16)):
        cut[axis] = slice(t, t + n, 2)
        out = k * p[tuple(cut)] if out is None else np.add(out, k * p[tuple(cut)], out=out)
    return out


def _smooth(a):
    for axis in (-1, -2):
        n = a.shape[axis]
        p = np.pad(a, [(2, 2) if q == axis % a.ndim else (0, 0) for q in range(a.ndim)], 'edge')
        cut, out = [slice(None)] * a.ndim, None
        for t, k in enumerate((1 / 16, 4 / 16, 6 / 16, 4 / 16, 1 / 16)):
            cut[axis] = slice(t, t + n)
            out = k * p[tuple(cut)] if out is None else np.add(out, k * p[tuple(cut)], out=out)
        a = out
    return a


def reduce(a):
    return _shrink(_shrink(a, -1), -2)


def expand(a, shape):
    for axis, n in ((-1, shape[1]), (-2, shape[0])):
        a = np.moveaxis(a, axis, -1)
        p = np.concatenate([a[..., :1], a, a[..., -1:]], -1)
        out = np.empty((*a.shape[:-1], n), a.dtype)
        even = 0.125 * p[..., :-2]
        even += 0.75 * p[..., 1:-1]
        even += 0.125 * p[..., 2:]
        out[..., 0::2] = even[..., :(n + 1) // 2]
        out[..., 1::2] = (0.5 * (p[..., 1:-1] + p[..., 2:]))[..., :n // 2]
        a = np.moveaxis(out, -1, axis)
    return np.ascontiguousarray(a)


def gaussian(a, bands):
    out = [a]
    for _ in range(bands):
        out.append(reduce(out[-1]))
    return out


def differences(g):
    """Gaussian levels as the merge splits them: what each size adds to the next larger one, and the last."""
    return [a - expand(b, a.shape) for a, b in zip(g, g[1:])] + [g[-1]]


def collapse(levels):
    a = levels[-1]
    for lv in levels[-2::-1]:
        a = expand(a, lv.shape) + lv
    return a


def _slopes(m):
    p = np.pad(m, 1, 'edge')
    up, mid, down = p[:-2], p[1:-1], p[2:]
    gx = 0.5 * (mid[:, 2:] - mid[:, :-2])
    gy = 0.5 * (down[:, 1:-1] - up[:, 1:-1])
    gxy = ((down[:, 2:] - down[:, :-2]) - up[:, 2:]) + up[:, :-2]
    return 0.25 * gx, 0.25 * gy, gxy * 0.015625


def _pair_slope(m):
    p = np.pad(m, 1, 'edge')
    return 0.125 * ((p[1:-1, 2:] - p[1:-1, :-2]) - (p[2:, 1:-1] - p[:-2, 1:-1]))


def lifted(p):
    """The sites of a colour as their mean and what tells them from it: so the merge folds them."""
    q = p.copy()
    if len(p) == 4:
        a, b = (p[s] for s in PAIR)
        q[PAIR[0]] = m = 0.5 * (a + b)
        q[PAIR[1]] = 0.5 * (a - b) - _pair_slope(m)
        return q
    for slots in SLOTS:
        a, b, c, d = (p[s] for s in slots)
        q[slots[0]] = m = 0.25 * (((a + b) + c) + d)
        x, y, xy = _slopes(m)
        q[slots[1]] = 0.25 * (((b + d) - a) - c) - x
        q[slots[2]] = 0.25 * (((c + d) - a) - b) - y
        q[slots[3]] = 0.25 * (((a + d) - b) - c) - xy
    return q


def unlifted(q):
    p = q.copy()
    if len(q) == 4:
        m, d = q[PAIR[0]], q[PAIR[1]] + _pair_slope(q[PAIR[0]])
        p[PAIR[0]], p[PAIR[1]] = m + d, m - d
        return p
    for slots in SLOTS:
        m = q[slots[0]]
        x, y, xy = (q[s] + v for s, v in zip(slots[1:], _slopes(m)))
        p[slots[0]], p[slots[1]] = ((m - x) - y) + xy, ((m + x) - y) - xy
        p[slots[2]], p[slots[3]] = ((m - x) + y) - xy, ((m + x) + y) + xy
    return p


def _added(a):
    """The sum of `a`, one value after another as the engine adds them."""
    return np.add.accumulate(a)[-1]


def _power(a, n):
    out = F(1)
    while n:
        out, a, n = out * a if n & 1 else out, a * a, n >> 1
    return out


@functools.lru_cache
def noise_gain(bands):
    """The share of white noise's power that each size holds, on the engine's own made fields: what it
    reckons with where a plane's own noise was not measured."""
    n = 8 << bands
    n = max(n, 256)
    # One step of the engine's generator is s * M + A, modulo 2 ** 64; all steps at once.
    m, a = np.uint64(6364136223846793005), np.uint64(1442695040888963407)
    total, count = np.zeros(bands + 1), np.zeros(bands + 1)
    with np.errstate(over='ignore'):
        power = np.multiply.accumulate(np.full(n * n, m))
        added = a * (np.uint64(1) + np.concatenate([[np.uint64(0)], np.add.accumulate(power[:-1])]))
        for r in range(32):
            state = np.uint64(0x2545F4914F6CDD1D) ^ (np.uint64(r) * np.uint64(0x9E3779B97F4A7C15))
            field = ((power * state + added) >> np.uint64(33)).astype(F) / F(1 << 31) - F(1)
            field -= _added(field) / F(n * n)
            field *= F(1) / np.sqrt(_added(field * field) / F(n * n))
            for k, lv in enumerate(differences(gaussian(field.reshape(n, n), bands))):
                q = min(4, lv.shape[0] // 4)
                inner = lv[q:lv.shape[0] - q, q:lv.shape[1] - q].astype(np.float64)
                total[k] += (inner ** 2).sum()
                count[k] += inner.size
    return (total / count).astype(F)


# ---- how much a plane counts -----------------------------------------------------------------------

def _ln(a):
    return np.log(a.astype(np.float64)).astype(F)


def _ramp(x, low, high):
    """0 at `low` and under it, 1 from `high` on, straight in the logarithm between."""
    with np.errstate(divide='ignore', invalid='ignore'):
        r = np.clip((np.log(x) - np.log(F(low))) / (np.log(F(high)) - np.log(F(low))), 0, 1)
    return np.where(x > F(low), r, F(0)).astype(F)


def _box(a, r):
    """The mean over 2 r + 1 samples each way, of those that are there."""
    for axis in (1, 0):
        a = np.moveaxis(a, axis, 0)
        c = np.concatenate([np.zeros((1, *a.shape[1:])), np.cumsum(a.astype(np.float64), 0)])
        i = np.arange(len(a))
        lo, hi = np.maximum(i - r, 0), np.minimum(i + r + 1, len(a))
        a = np.moveaxis(((c[hi] - c[lo]) / (hi - lo).reshape(-1, *[1] * (a.ndim - 1))).astype(F), 0, axis)
    return a


def _chosen(told, n, zmax, zsum, lsum, esum):
    """How far one size chooses planes, 1, and how far it averages all, 0: the engine's three tests."""
    deep = max(F(n) / F(17), F(1))
    scaled = [[F(1) + (F(v) - F(1)) * deep for v in told[name]] for name in ('coherence', 'wide')]
    rest = np.maximum(zsum - zmax, 0) / F(n - 1)
    with np.errstate(divide='ignore', invalid='ignore'):
        typical = np.clip(np.log(rest / 2) / F(np.log(2)), 0, 1)
        stands = np.where(rest > 0, np.maximum(_ramp(zmax / rest, *told['dominance']), typical), F(1))
        power = lsum * lsum
        near = np.where(esum > 0, _ramp(_smooth(power) / esum, *scaled[0]), F(1))
        wide = _box(esum, WIDE)
        far = np.where(wide > 0, _ramp(_box(power, WIDE) / wide, *scaled[1]), F(0))
    return np.maximum(np.maximum(stands, near), far).astype(F)


def _node(n):
    return np.ldexp(1.0 + 0.5 * (n & 1), (n >> 1) - 127)


def _haze_share(e, most):
    """What the haze switch leaves of a plane's weight, by its evidence `e` and the greatest of any plane."""
    e, most = np.maximum(e, F(1 / 16)), np.maximum(most, F(1 / 16))
    power = 16.0 * np.clip((most / F(GATE) - F(0.7)) / F(0.7), 0, 1).astype(np.float64)
    top = (most.view(np.uint32) >> 22).astype(np.int64) + 1
    n = (e.view(np.uint32) >> 22).astype(np.int64)
    under, over = _node(n), _node(n + 1)
    share = (e - under) / (over - under)

    def left(q):
        ratio = np.where(q + 6 <= top, 1 / 16, _node(q) / most)
        return np.exp(np.maximum(power * np.log(np.minimum(ratio / 0.5, 1)), -60))
    return np.where(power > 0, (1 - share) * left(n) + share * left(n + 1), 1.0)


def _held(evidence, unit, light):
    """The evidence that a plane is let in with under relative-contrast: none where its finest detail is under
    0.04 of its own light, all of it from 0.08 on."""
    l1 = np.maximum(light, F(1))
    least, full = F(0.04) * l1, F(0.08) * l1
    detail = np.sqrt(np.maximum(evidence - 1, 0) * unit)
    out = evidence * np.clip((detail - least) / (full - least), 0, 1)
    return np.where((light <= 0) | (evidence <= 1), F(0), out)


# ---- the merge -------------------------------------------------------------------------------------

def _in_order(work, n, take, threads=THREADS):
    """`take(q, work(q))` for q = 0, 1, ...: the work side by side, the taking one after another."""
    with concurrent.futures.ThreadPoolExecutor(threads) as pool:
        waiting = collections.deque()
        for q in range(n):
            waiting.append((q, pool.submit(work, q)))
            if len(waiting) > threads:
                k, first = waiting.popleft()
                take(k, first.result())
        for k, one in waiting:
            take(k, one.result())


def _haze_of(recipe):
    """What the recipe asks of the haze switch, or a refusal: this file knows no other switch."""
    from . import NotTold
    recipe = {k: v.strip() for k, v in recipe.items()}
    haze = recipe.pop(HAZE, 'off')
    if haze not in ('off', 'relative', 'relative-contrast') or recipe:
        raise NotTold(f'the merge in numpy knows the engine as it stands and {HAZE}=relative or relative-contrast, '
                      f'and nothing of {", ".join(recipe) or haze}. fold(w, recipe) takes it')
    return haze


class Merge:
    """The engine's merge of everything a window kept, opened: one for each window and recipe. No call hands
    it out."""

    def __init__(self, w, recipe):
        from . import NotTold
        self.w, self.recipe, self.haze = w.wide, dict(recipe), _haze_of(recipe)
        merge = w.about['merge']
        if (merge['select'], merge['base'], merge['gate']) != ('SoftPower', 'WeightedFromCoarsest', GATE):
            raise NotTold('this window was filled by a merge that chooses in another way than the one written here')
        self.n, self.bands = len(w.frames), len(w.about['thresholds'])
        _, _, wide, high = w.about['rect']
        self.shapes = [(high, wide)]
        for _ in range(self.bands):
            h, v = self.shapes[-1]
            self.shapes.append(((h + 1) // 2, (v + 1) // 2))
        self.grid = high * wide
        self.powers = [min(F(merge['exponent']) * _power(F(merge['sharpen']), self.bands - 1 - k), F(MOST_POWER))
                       for k in range(self.bands)]
        self.sites = w.about['planes']
        self.engine = None
        self._first()
        self.levels = self.merged()                             # of every size, as the engine merges it

    def gb(n, grid, sites):
        """About how much memory it takes, in GB: the weights that are kept, and the work beside them."""
        kept = n * grid * 4 * 4 / 3 * (1 + 2 / 16) + 8 * sites * grid * 4
        return (kept + THREADS * (5 * sites + 30) * grid * 4) / 1e9
    gb = staticmethod(gb)

    def _beta(self, q):
        own = self.w.frames[q]['beta']
        return [F(v) for v in own[:self.bands]] + list(noise_gain(self.bands)[len(own):self.bands])

    def _first(self):
        """Pass one: each plane's weights, and what the gate, the clamp and the haze switch need of all
        planes."""
        shapes, bands, haze = self.shapes, self.bands, self.haze != 'off'
        self.weights = [np.empty((self.n, *s), F) for s in shapes]
        held = {k: np.empty((self.n, *shapes[k]), F) for k in range(FINEST, bands + 1)} if haze else {}
        sums = [[np.zeros(s, F) for s in shapes[:bands]] for _ in range(4)]             # zmax, zsum, lsum, esum
        self.low = np.full((self.sites, *shapes[0]), np.inf, F)
        self.high = np.full((self.sites, *shapes[0]), -np.inf, F)

        def work(q):
            data = self.w._read(q)
            planes, beta = data[:-1], self._beta(q)
            light = gaussian(0.5 * (planes[1] + planes[2]), bands)
            noise = gaussian(data[-1], bands)
            given, evidence, fine = [], None, None
            for k, lv in enumerate(differences(light)[:bands]):
                energy = _smooth(lv * lv)
                power = beta[k] * np.maximum(noise[k], 0)
                unit = np.maximum(power, F(1))
                z = energy / unit
                evidence = z if k == 0 else 2 * reduce(evidence) + z
                fine = z if k == 0 else reduce(fine) if haze else None
                floor = F(GATE) * power
                over = np.maximum(unit * evidence / F((2 << k) - 1) - floor, 0)
                r = over / np.maximum(floor, 1) / F(SNR)
                some = r > 0
                weight = np.zeros_like(r)
                weight[some] = np.exp(np.clip(self.powers[k] * _ln(r[some]), -60, 80).astype(np.float64))
                self.weights[k][q] = weight
                if k in held:
                    held[k][q] = self._evidence(fine, beta, noise[k], light[k])
                given.append((z, lv, energy))
            self.weights[bands][q] = reduce(weight)
            if haze:
                held[bands][q] = self._evidence(reduce(fine), beta, noise[bands], light[bands])
            return planes, given

        def take(q, found):
            planes, given = found
            np.minimum(self.low, planes, out=self.low)
            np.maximum(self.high, planes, out=self.high)
            for k, (z, lv, energy) in enumerate(given):
                np.maximum(sums[0][k], z, out=sums[0][k])
                sums[1][k] += z
                sums[2][k] += lv
                sums[3][k] += energy

        _in_order(work, self.n, take)
        for k, w in enumerate(self.weights):
            # Only the quotient of two planes' weights counts, and they run over 60 powers of ten: from here on
            # the first plane at a sample has 1, so that nobody's square of one leaves what a float holds.
            top = w.max(0)
            some = top > 0
            if k in held:
                most = np.maximum(held[k].max(0), F(1 / 16))
                exact = np.array([a.astype(np.float64) * _haze_share(e, most) for a, e in zip(w, held[k])])
                top = exact.max(0)
                w[:] = np.divide(exact, top, out=np.zeros_like(exact), where=some)
            else:
                for a in w:
                    np.divide(a, top, out=a, where=some)
        told = self.w.about['thresholds']
        self.chosen = [None if told[k] is None or self.n < 2 else _chosen(told[k], self.n, *(s[k] for s in sums))
                       for k in range(bands)]
        self.chosen.append(None if self.chosen[-1] is None else reduce(self.chosen[-1]))
        for a in (*self.weights, self.low, self.high, *(c for c in self.chosen if c is not None)):
            a.setflags(write=False)

    def _evidence(self, fine, beta, noise, light):
        if self.haze == 'relative':
            return fine
        return _held(fine, np.maximum(beta[0] * np.maximum(noise, 0), F(1)), light)

    def merged(self, weights=None, chosen=None, planes=None):
        """The merged levels, as they are folded. `weights` {size: its weights, or a function of the plane's
        place in the row} and `chosen` {size: share} take the place of the engine's own; only the sizes they
        name are merged then, {size: level}. `planes(q)`: another light than the window's own."""
        mine = weights or {}
        part = weights is not None or chosen is not None
        only = sorted({*mine, *(chosen or {})}) if part else range(self.bands + 1)
        deep = max(only, default=0)
        kind = {k: np.float64 if part or planes is not None else F for k in only}
        num, mean = ({k: np.zeros((self.sites, *self.shapes[k]), kind[k] if n == 0 else F) for k in only}
                     for n in range(2))
        den = {k: np.zeros(self.shapes[k], kind[k]) for k in only}

        def work(q):
            sites = lifted(self.w._read(q)[:-1] if planes is None else planes(q))
            out = {k: np.empty((self.sites, *self.shapes[k]), F) for k in only}
            for s, site in enumerate(sites):
                g = gaussian(site, min(deep + 1, self.bands))
                for k in only:
                    out[k][s] = g[k] if k == self.bands else g[k] - expand(g[k + 1], g[k].shape)
            return out

        with concurrent.futures.ThreadPoolExecutor(THREADS) as side:
            def take(q, levels):
                for k in only:
                    w = mine.get(k, self.weights[k])
                    w = np.asarray(w(q) if callable(w) else w[q], kind[k])
                    den[k] += w

                    def add(s, k=k, w=w):
                        num[k][s] += w * (levels[k][s] / F(SCALE))
                        mean[k][s] += levels[k][s]
                    list(side.map(add, range(self.sites)))
            _in_order(work, self.n, take)

        out = {}
        for k in only:
            some = den[k] > 0
            plain = mean[k] * (F(1) / F(self.n))
            taken = np.divide(num[k], den[k], out=np.zeros_like(num[k]), where=some[None]) * SCALE
            b = self.chosen[k] if k not in (chosen or {}) else np.asarray(chosen[k], F)
            if b is not None:
                taken = np.where(b < 1, plain + b * (taken - plain), taken)
            out[k] = np.where(some, taken, plain).astype(F)
        return out if part else [out[k] for k in only]

    def total(self, levels):
        """The sum of all sizes, site by site: the merge before its clamp."""
        with concurrent.futures.ThreadPoolExecutor(THREADS) as pool:
            return unlifted(np.array(list(pool.map(collapse, zip(*levels)))))

    # -- upright, for the caller --

    def up(self, a):
        return np.rot90(a, self.w.turn, (-2, -1))

    def lying(self, a):
        return np.rot90(a, -self.w.turn, (-2, -1))

    def shown(self, w, sites):
        """Site planes over all that was kept, as the upright picture of the window's place."""
        from . import _picture
        return w._stand(_picture(w, sites))

    def on_grid(self, w, a):
        """An upright array over the window's place, on the merge's grid over all that was kept; 0 outside
        it."""
        a = np.rot90(np.asarray(a, F), -w.turn)
        a = 0.25 * (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2])
        x, y = ((w._place[q] - w._rect[q]) // 2 for q in (0, 1))
        out = np.zeros(self.shapes[0], F)
        out[y:y + a.shape[0], x:x + a.shape[1]] = a
        return out


class Sizes:
    """What a function of yours is given by `replay`: the merge's own choice of planes, size of detail by
    size, upright, over everything that the window kept. `sizes[s]` is size s in pixels and `numbers[k]` the
    plane of the stack that comes k-th. `weights[s]`, [k, i, j], is how much plane k counts at size s; 1 for
    the plane that counts most at that sample, 0 for all where none counts. `chosen[s]`, [i, j], is 1 where
    size s chooses planes and 0 where it averages all, None without the gate. Size s has a sample every `2
    << s` pixels; `at(s)` says where they lie, and `to` brings an array from the samples of one size to
    those of another. The arrays cannot be written to: make new ones."""

    def __init__(self, m):
        self._m = m
        self.sizes, self.numbers = m.w.sizes, m.w.numbers
        self.weights = [m.up(a) for a in m.weights]
        self.chosen = [None if a is None else m.up(a) for a in m.chosen]

    def at(self, s):
        """Where the samples of size s lie: two arrays [i, j], x and y in the full-size upright picture."""
        m, (h, v) = self._m, self._m.shapes[s]
        x, y = np.meshgrid(*((n * (2 << s)) + 0.5 + m.w._rect[q] for q, n in enumerate((np.arange(v), np.arange(h)))))
        wide, high = m.w._size
        x, y = [(x, y), (y, wide - 1 - x), (wide - 1 - x, high - 1 - y), (high - 1 - y, x)][m.w.turn]
        return m.up(x), m.up(y)

    def to(self, a, s, t):
        """An array [..., i, j] at the samples of size s, brought to those of size t as the merge does it."""
        a = self._m.lying(np.asarray(a))
        for k in range(s, t):
            a = reduce(a)
        for k in range(s, t, -1):
            a = expand(a, self._m.shapes[k - 1])
        return self._m.up(a)


class Replayed:
    """A merge that was made in numpy. `light` is the merge, `total` the sum of all sizes before the last
    clamp, `low` and `high` the darkest and the brightest plane there, `today` the engine's merge under the
    same switches; all [i, j, red green blue] in sensor steps (DN), over the window's place. `off` is how
    far the replay without your functions is from the engine's fold of this window, `off_total` the same for
    the sum before the clamp: (99 % of the values are within so many DN, the greatest distance of all).
    `recipe` is the list of switches."""

    _source = 'merge made in numpy with replay'         # in words, for the foot of a sheet

    def __init__(self, w, m, levels, total, light, sizes, weights=None, chosen=None, soft=None):
        self._w, self._m, self._levels, self._sizes, self._place_of = w, m, levels, sizes, _whose(w)
        self._filled = _filled_with(w)
        self._source += ''.join(f', of {m}' for m in getattr(w, 'marks', ()))
        self._given = weights or {}, chosen or {}, soft
        self.total, self.light = total, light
        self.low, self.high = m.shown(w, m.low), m.shown(w, m.high)
        self.today = m.today(w)
        self.off, self.off_total = m.off
        self.recipe = m.recipe

    def _parts(self, s, cut):
        """Over the samples `cut` of size s, upright: each plane's part of the merged level, on average, and
        how far planes are chosen there. A merged level is a sum of the planes' levels, and these are its
        factors."""
        m, (weights, chosen, soft) = self._m, self._given
        n, cut = m.n, (..., *cut)

        def of(w, b):
            w = w.astype(np.float64)
            den, b = w.sum(0), np.ones(w.shape[1:]) if b is None else m.up(b)[cut]
            some = den > 0
            part = np.where(some, b * w / np.where(some, den, 1) + (1 - b) / n, 1 / n)
            return part, np.where(some, b, 0)
        part, b = of(m.up(m.weights[s])[cut], m.chosen[s])
        if s in weights or s in chosen:
            w = weights.get(s, lambda q: m.weights[s][q])
            mine = of(np.array([m.up(w(q))[cut] for q in range(n)]), chosen.get(s, m.chosen[s]))
            share = 1 if soft is None else m.up(soft[s])[cut]
            part, b = ((1 - share) * old + share * new for old, new in zip((part, b), mine))
        none = m.chosen[s] is None and s not in chosen
        return part.reshape(n, -1).mean(1), None if none else float(np.mean(b))

    def _noise(self, draws, seed):
        """See `measure.noise_in`: the spread of the noise in green now, today and in one plane."""
        from .detail import blur
        m, w, (weights, chosen, soft) = self._m, self._w, self._given
        told = {}

        def of(q):
            """The noise of a site of plane q at a light of 0, and what each count adds: the window knows
            that of the mean of the two greens, which is half as much."""
            data = m.w._read(q)
            light = np.maximum(0.5 * (data[1] + data[2]), 0)[::5, ::5].ravel()
            order, var = light.argsort(), data[-1][::5, ::5].ravel()
            fifth = max(len(order) // 5, 1)
            (dim, low), (lit, high) = ([np.median(a[part]) for a in (light, var)]
                                       for part in (order[:fifth], order[-fifth:]))
            slope = max((high - low) / max(lit - dim, 1e-6), 0)
            told[q] = max(2 * (low - slope * dim), 0), 2 * slope
            return data[:-1]

        def drawn(q, d):
            sites = of(q)
            dark, slope = told[q]
            made = np.random.default_rng([seed, d, q]).standard_normal(sites.shape, F)
            return made * np.sqrt(F(dark) + F(slope) * np.maximum(sites, 0))

        power = [0.0, 0.0]
        for d in range(draws):
            levels = m.merged(planes=lambda q, d=d: drawn(q, d))
            mine = list(levels)
            if weights or chosen:
                for k, lv in m.merged(weights, chosen, lambda q, d=d: drawn(q, d)).items():
                    mine[k] = lv if soft is None else (1 - soft[k]) * levels[k] + soft[k] * lv
            for n, one in enumerate((mine, levels) if weights or chosen else (mine,)):
                power[n] = power[n] + blur(m.shown(w, m.total(one))[..., 1] ** 2, 4) / draws
        dark, slope = np.median(list(told.values()), 0)
        one = np.sqrt(np.maximum(dark + slope * np.maximum(m.today(w)[..., 1], 0), 1e-6))
        now, today = (None if np.isscalar(p) else np.sqrt(p).astype(F) for p in power)
        return now, today, one.astype(F)

    def __repr__(self):
        d = np.abs(self.light - self.today)
        moved = 'It is the merge as it stands.' if not d.any() else (
            f'Your functions moved {(d > 0).mean():.1%} of the values, half of those by over '
            f'{np.median(d[d > 0]):.2f} DN.')
        return f'{moved} {_said(self.off)}'


def _said(off):
    return (f'Without your functions the replay of this window is within {off[0]:.4f} DN of the engine at 99 % of the '
            f'values, and {off[1]:.2f} DN off at most.')


def _distance(a, b):
    d = np.abs(a - b)
    return float(np.percentile(d, 99)), float(d.max())


_last = {}                                                      # one opened merge: (folder, recipe) -> Merge


def opened(w, recipe, on, filled_by):
    """The merge of this window under this recipe, opened, and checked against the engine's fold."""
    from . import NotTold, _aloud, fold, render
    recipe = dict(w.recipe if recipe is None else recipe)
    _haze_of(recipe)
    key = str(w.folder), tuple(sorted(recipe.items()))
    m = _last.get(key)
    if m is None:
        _last.clear()                                           # one is held at a time
        _, _, wide, high = w.about['rect']
        need, free = Merge.gb(len(w.frames), wide * high, w.about['planes']), render.available()
        if need > MOST_GB:
            raise NotTold(f'{len(w.frames)} planes over the {2 * wide} x {2 * high} pixels that were kept need about '
                          f'{need:.0f} GB in numpy, and this call takes {MOST_GB:.0f} at most: open a smaller place')
        if free - need < LEAVE_GB:
            raise NotTold(f'it needs about {need:.1f} GB and {free:.1f} GB are free, of which {LEAVE_GB:.0f} are to '
                          'stay free: ask again later')
        engine = [fold(w.wide, recipe, without=part, on=on, filled_by=filled_by).light for part in (None, 'clamp')]
        m = Merge(w, recipe)
        total = m.total(m.levels)
        mine = [m.shown(m.w, a) for a in (np.minimum(np.maximum(total, m.low), m.high), total)]
        m.engine = engine
        m.mine = mine
        _last[key] = m
    i, j = (a - b for a, b in zip(w.where(0, 0)[::-1], m.w.where(0, 0)[::-1]))
    cut = np.s_[i:i + w.shape[0], j:j + w.shape[1]]
    m.off = [_distance(a[cut], b[cut]) for a, b in zip(m.mine, m.engine)]
    m.today = lambda w: m.mine[0][cut]
    m.today_total = lambda w: m.mine[1][cut]
    for off, what in zip(m.off, ('', ' before the clamp')):
        if not (off[0] <= NEAR and off[1] <= FAR):
            raise NotTold(f'the merge in numpy is not the engine\'s here{what}: 99 % of the values are within '
                          f'{off[0]:.3f} DN of its fold, where the line is {NEAR}, and the farthest is {off[1]:.2f} DN '
                          f'off, where the line is {FAR}. Nothing it says of this window is to be believed')
    _aloud(_said(m.off[0]))
    return m


def _checked(m, given, what):
    """What a function gave for some sizes, by size, lying."""
    if not isinstance(given, dict):
        raise TypeError(f'{what} gives a dict, {{size: array}}; it gave {type(given).__name__}')
    out = {}
    for s, a in given.items():
        if s not in range(m.bands + 1):
            raise ValueError(f'{what} named size {s}: they run from 0 to {m.bands}')
        shape = np.rot90(np.empty(m.shapes[s], bool), m.w.turn).shape

        def right(a, s=s, shape=shape):
            a = np.asarray(a, np.float64 if what == 'vote' else F)
            if a.shape[-2:] != shape or not np.isfinite(a).all() or a.min() < 0:
                raise ValueError(f'{what}, size {s}: numbers of 0 and over, {shape[0]} x {shape[1]} of them; it gave '
                                 f'{a.shape}, from {a.min()} to {a.max()}')
            return m.lying(a)
        if what == 'vote':
            if not callable(a) and len(a) != m.n:
                raise ValueError(f'vote, size {s}: one array for each of the {m.n} planes, or a function of k')
            out[s] = lambda q, a=a, right=right: right(a(q) if callable(a) else a[q])
        else:
            a = right(np.broadcast_to(a, shape) if np.ndim(a) == 0 else a)
            if a.max() > 1:
                raise ValueError(f'choose, size {s}: a share is 1 at most; it gave {a.max()}')
            out[s] = a
    return out


@call
def replay(w, recipe=None, *, vote=None, choose=None, last=None, inside=None, on='card', filled_by=None):
    """Merges an opened place in numpy, with a function of yours in the place of one step.

    When: I know which step of the merge spoils this place. What if it chose its planes by a rule of mine?
    Changes: nothing. It is a try in memory: neither the window, the photograph nor any file is touched. It
        never asks.
    Group: Change the merge
    Asked as: try a cure, own rule, my own merge, change a step, rule, vote, weights, which planes may count, only planes
        near the sharp one, instead of the clamp, no clamp, sum before the clamp, replay a smaller place, a smaller piece of a kept window, prototype, experiment, numpy merge
    Arguments:
        w (a window): what `window` gave. A smaller place of a kept window is a window too: window(folder, at=(x, y), size=300).
        recipe (engine switches, {name: value}): as for `fold`. It knows STREHL_PYRAMID_COARSE_EVIDENCE and
            refuses others.
        vote (a function): vote(h) gives {s: weights [k, i, j]} for the sizes s that it changes, or {s: a
            function of k that gives [i, j]}. h holds the weights, not the evidence behind them:
            h.weights[s], h.chosen[s], h.sizes, h.numbers; h.at(s) and h.to(a, s, t) go with them. help(h)
            says what each is. vote alone leaves the averaging as it was: give choose too. Where all your
            weights are 0, the mean of all planes is taken, not the engine's merge.
        choose (a function): choose(h) gives {s: 0 to 1, a number or [i, j]}: 1 chooses planes by weight, 0
            averages all.
        last (a function): last(total, low, high) gives the light, in place of the clamp between low and
            high.
        inside (a mask, 0 to 1): [i, j] over the place. Outside it the merge stays, but each size is mixed
            at its own softness, so the large ones reach over its edge.
        on ('card', 'processor' or 'both'): where the engine's folds are made that the replay is held
            against.
        filled_by (a build's name): as for `fold`, for a window that another build filled.
    Example:
        import numpy
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['pit'], size=200, store=m.store)
        def near(h):                                     # sizes 0 to 2 take only planes within 2 of the best at size 3
            best = h.weights[3].argmax(0)
            far = abs(numpy.arange(len(h.numbers))[:, None, None] - best) > 2
            return {s: h.weights[s] * (h.to(far * 1.0, 3, s) < .5) for s in range(3)}
        a = replay(w, vote=near)
        print(a)                                         # what it moved, and how far to believe it
        numpy.hstack([a.today, a.light])
    Gives: a merge: .light; .total, the sum before the clamp; .low and .high, the darkest and the brightest
        plane; .today, the merge without your functions. help(a) says what each is. It is held against the
        engine first, on this window: two folds, with the clamp and without. .off is the distance, and every
        use prints it. Where it is over 0.02 DN at 99 % of the values, or over 0.5 DN at any, it refuses.
    Costs: memory for all that the window KEPT, border and all, and not for the size= that you opened: by the bench's own
        reckoning 3.3 GB for 182 planes of 2,004 x 1,800 pixels, 5.6 for 131 of 2,592 x 2,592, and 9.3 for 151 of
        4,344 x 2,478, which is refused. More with functions of yours. Of the
        5.6 some 2 stay until another window or recipe is asked for, and as long as you hold what it gave. Over 8
        GB, or where less than 10 GB would stay free, it refuses. vote is called once with arrays of all
        planes: a copy of size 0 alone is 0.9 GB for those 131, so give a function of k for a large place. The two
        folds take no lock, as `fold` does not.
    Cannot: prove your change. The distance is of the merge as it stands: no engine holds yours, so nothing
        checks it but your eye and the measures. It says nothing of the glint layer and the restoration,
        which come later. What helps here goes into a build of the engine, and window(program=...) or a
        whole render shows it.
    Near: fold, by_size, window
    """
    m = opened(w, recipe, on, filled_by)
    h = Sizes(m)
    weights = _checked(m, vote(h), 'vote') if vote else {}
    chosen = _checked(m, choose(h), 'choose') if choose else {}
    mask = None
    if inside is not None:
        mask = np.asarray(inside, F)
        if mask.shape != w.shape or not np.isfinite(mask).all() or mask.min() < 0 or mask.max() > 1:
            raise ValueError(f'inside: numbers from 0 to 1, {w.shape[0]} x {w.shape[1]} of them, the place\'s pixels')
    levels = list(m.levels)
    soft = None if mask is None else gaussian(m.on_grid(w, mask), m.bands)
    if weights or chosen:
        for k, lv in m.merged(weights, chosen).items():
            levels[k] = lv if soft is None else (1 - soft[k]) * levels[k] + soft[k] * lv
        total = m.shown(w, m.total(levels))
    else:
        total = m.today_total(w)
    a = Replayed(w, m, levels, total, None, h, weights, chosen, soft)
    a.light = np.minimum(np.maximum(total, a.low), a.high)
    if last is not None:
        made = np.asarray(last(total, a.low, a.high), F)
        if made.shape != total.shape or not np.isfinite(made).all():
            raise ValueError(f'last gives finite light of the shape {total.shape}; it gave {made.shape}')
        if mask is None:
            a.light = made
        else:
            soft = mask.reshape(*mask.shape, *[1] * (made.ndim - 2))
            a.light = (1 - soft) * a.light + soft * made
    return a
