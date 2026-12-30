"""The trial of part 4 of pass-lines.md: the merge of `replay` with planes chosen by all three colours. No engine is changed, no card is used.

A `Cut` is a part of a kept window that Merge of scripts/bench/replay.py takes for a window. `Rule` is that Merge with another way of finding the evidence; everything after
it, the averaging, the lift, the clamp, is the bench's own code."""
import functools
import importlib

import numpy as np

from measure import GRAIN

r = importlib.import_module('bench.replay')                     # the module; bench.replay is the call

F = np.float32
SITES = {'red': (6, 8), 'green': r.PAIR, 'blue': (7, 9)}        # the same two px of each four in each colour
OWN = [(g / GRAIN[0][1]) ** 2 for g in GRAIN[0]]                # a colour's noise power over that of green
WAYS = 'today', 'strongest', 'sum'
r.THREADS = 2
r._in_order = functools.partial(r._in_order, threads=2)         # two planes at a time: under 2.5 GB


class Cut:
    """`x, y, side` in px of what the window kept, lying, multiples of 256 from its corner, so that the sizes fall as in the whole."""

    def __init__(self, w, x, y, side):
        w = w.wide
        assert x % 256 == y % 256 == side % 2 == 0
        a, b, wide, high = w.about['rect']
        self.x, self.y = x // 2, y // 2
        self.w, self.h = min(side // 2, wide - self.x), min(side // 2, high - self.y)
        self.about = {**w.about, 'rect': [a + self.x, b + self.y, self.w, self.h]}
        self.whole_window, self.wide = w, self
        self.frames, self.numbers, self.turn, self.sizes = w.frames, w.numbers, w.turn, w.sizes
        self.shape = (2 * self.w, 2 * self.h) if self.turn % 2 else (2 * self.h, 2 * self.w)

    def _read(self, q):
        return self.whole_window._read(q)[:, self.y:self.y + self.h, self.x:self.x + self.w]

    def _stand(self, a):
        return np.rot90(a, self.turn)

    def of(self, picture):
        """The same part of an upright picture of all that the window kept."""
        lying = np.rot90(picture, -self.turn)
        return np.rot90(lying[2 * self.y:2 * (self.y + self.h), 2 * self.x:2 * (self.x + self.w)], self.turn)


class Rule(r.Merge):
    """`way`: one of WAYS. `noise`: dark and slope of one shot. `own`: a colour's noise power over green's. `shuffled`: a seed; then each plane is chosen by another plane's drawing."""

    def __init__(self, cut, recipe, way, noise, own=OWN, shuffled=None):
        self.way, self.noise, self.own = way, noise, own
        n = len(cut.frames)
        self.order = np.arange(n) if shuffled is None else np.random.default_rng(shuffled).permutation(n)
        super().__init__(cut, recipe)

    def _first(self):
        shapes, bands, haze = self.shapes, self.bands, self.haze != 'off'
        self.weights = [np.empty((self.n, *s), F) for s in shapes]
        held = {k: np.empty((self.n, *shapes[k]), F) for k in range(r.FINEST, bands + 1)} if haze else {}
        colours = ['green'] if self.way == 'today' else list(SITES)
        sums = {c: [[np.zeros(s, F) for s in shapes[:bands]] for _ in range(4)] for c in colours}
        self.low, self.high = np.full((self.sites, *shapes[0]), np.inf, F), np.full((self.sites, *shapes[0]), -np.inf, F)
        join = (lambda a: a[0]) if self.way == 'today' else (lambda a: np.maximum.reduce(a)) if self.way == 'strongest' else (lambda a: np.mean(a, 0, dtype=F))

        def work(q):
            data = self.w._read(q)
            planes = data[:-1]
            other = self.order[q]
            if other != q:
                data = self.w._read(other)
            beta, seen = self._beta(other), data[:-1]
            base = .5 * (seen[1] + seen[2])
            over, given, evidence = [], {}, []
            for c in colours:
                a, b = SITES[c]
                own = .5 * (seen[a] + seen[b])
                spread = data[-1]
                if c != 'green':                                                # the window's own variance, carried from green's light to this colour's
                    dark, slope = self.noise
                    spread = spread * ((dark + slope * np.maximum(own, 0)) / (dark + slope * np.maximum(base, 0)) * F(self.own['red green blue'.split().index(c)])).astype(F)
                light, noise = r.gaussian(own, bands), r.gaussian(spread, bands)
                rows, pooled, fine, mine, its = [], None, None, [], {}
                for k, lv in enumerate(r.differences(light)[:bands]):
                    energy = r._smooth(lv * lv)
                    power = beta[k] * np.maximum(noise[k], 0)
                    unit = np.maximum(power, F(1))
                    z = energy / unit
                    pooled = z if k == 0 else 2 * r.reduce(pooled) + z
                    fine = z if k == 0 else r.reduce(fine) if haze else None
                    floor = F(r.GATE) * power
                    mine.append((unit * pooled / F((2 << k) - 1) - floor) / np.maximum(floor, 1) / F(r.SNR))
                    if k in held:
                        its[k] = self._evidence(fine, beta, noise[k], light[k])
                    rows.append((z, lv, energy))
                if haze:
                    its[bands] = self._evidence(r.reduce(fine), beta, noise[bands], light[bands])
                over.append(mine)
                evidence.append(its)
                given[c] = rows
            for k in range(bands):
                ratio = np.maximum(join([m[k] for m in over]), 0)
                some = ratio > 0
                weight = np.zeros_like(ratio)
                weight[some] = np.exp(np.clip(self.powers[k] * r._ln(ratio[some]), -60, 80).astype(np.float64))
                self.weights[k][q] = weight
            self.weights[bands][q] = r.reduce(weight)
            for k in held:
                held[k][q] = join([e[k] for e in evidence])
            return planes, given

        def take(q, found):
            planes, given = found
            np.minimum(self.low, planes, out=self.low)
            np.maximum(self.high, planes, out=self.high)
            for c, rows in given.items():
                for k, (z, lv, energy) in enumerate(rows):
                    np.maximum(sums[c][0][k], z, out=sums[c][0][k])
                    for s, v in zip(sums[c][1:], (z, lv, energy)):
                        s[k] += v

        r._in_order(work, self.n, take)
        for k, w in enumerate(self.weights):                                    # as in Merge._first
            top = w.max(0)
            some = top > 0
            if k in held:
                most = np.maximum(held[k].max(0), F(1 / 16))
                exact = [a.astype(np.float64) * r._haze_share(e, most) for a, e in zip(w, held[k])]
                top = np.maximum.reduce(exact)
                for a, e in zip(w, exact):
                    a[:] = np.divide(e, top, out=np.zeros_like(e), where=some)
            else:
                for a in w:
                    np.divide(a, top, out=a, where=some)
        told = self.w.about['thresholds']
        self.chosen = [None if told[k] is None or self.n < 2 else np.maximum.reduce([r._chosen(told[k], self.n, *(s[k] for s in sums[c])) for c in colours]) for k in range(bands)]
        self.chosen.append(None if self.chosen[-1] is None else r.reduce(self.chosen[-1]))

    def light(self):
        """The merge, clamped, upright."""
        return self.shown(self.w, np.minimum(np.maximum(self.total(self.levels), self.low), self.high))

    def drawn(self, seed=1):
        """Made noise of the planes' own light sent through these weights, upright: [i, j, red green blue]. No clamp."""
        dark, slope = self.noise
        grain = np.array([GRAIN[0][c] for _, _, c in self.w.about['sites']], F)[:, None, None]

        def noise(q):
            sites = self.w._read(q)[:-1]
            return np.random.default_rng([seed, q]).standard_normal(sites.shape, F) * np.sqrt(F(dark) + F(slope) * np.maximum(sites, 0)) * grain
        return self.shown(self.w, self.total(self.merged(planes=noise)))
