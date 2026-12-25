"""The merge with planes held against each other at ONE exposure's noise: `Even(kept, times)`.
A plane's detail counts against the noise that its long exposure would have at that light; what a shorter exposure adds to that noise is taken off the detail first, `times` over. Where no shorter exposure is, nothing changes.
    python -B even.py <window> <times> <out.npy> [slack]"""
from merge import *

F = np.float32
MODEL, SLACK = (F(.8898), F(.202)), F(1.25)                                        # the window's planes, model.py; a refused group has its own


class Even(R.Merge):
    def __init__(self, w, times, slack=SLACK, recipe=RECIPE):
        self.times, self.slack = F(times), F(slack)
        super().__init__(w, recipe)

    def _powers(self, V, L, beta):
        """The noise's power that detail is held against, and what the shorter exposure adds."""
        own = np.maximum(V, 0)
        one = np.minimum(own, self.slack * (MODEL[0] + MODEL[1] * np.maximum(L, 0)))
        return beta * one, beta * (own - one)

    def _first(self):
        """replay.Merge._first, but for `_powers`."""
        shapes, bands, haze = self.shapes, self.bands, self.haze != 'off'
        self.weights = [np.empty((self.n, *s), F) for s in shapes]
        held = {k: np.empty((self.n, *shapes[k]), F) for k in range(R.FINEST, bands + 1)} if haze else {}
        sums = [[np.zeros(s, F) for s in shapes[:bands]] for _ in range(4)]
        self.low = np.full((self.sites, *shapes[0]), np.inf, F)
        self.high = np.full((self.sites, *shapes[0]), -np.inf, F)

        def work(q):
            data = self.w._read(q)
            planes, beta = data[:-1], self._beta(q)
            light = R.gaussian(0.5 * (planes[1] + planes[2]), bands)
            noise = R.gaussian(data[-1], bands)
            given, evidence, fine = [], None, None
            for k, lv in enumerate(R.differences(light)[:bands]):
                energy = R._smooth(lv * lv)
                power, more = self._powers(noise[k], light[k], beta[k])
                unit = np.maximum(power, F(1))
                kept = np.maximum(energy - self.times * more, 0)
                z = kept / unit
                evidence = z if k == 0 else 2 * R.reduce(evidence) + z
                fine = z if k == 0 else R.reduce(fine) if haze else None
                floor = F(R.GATE) * power
                over = np.maximum(unit * evidence / F((2 << k) - 1) - floor, 0)
                r = over / np.maximum(floor, 1) / F(R.SNR)
                some = r > 0
                weight = np.zeros_like(r)
                weight[some] = np.exp(np.clip(self.powers[k] * R._ln(r[some]), -60, 80).astype(np.float64))
                self.weights[k][q] = weight
                if k in held:
                    held[k][q] = self._evidence(fine, beta, self._powers(noise[k], light[k], F(1))[0], light[k])
                given.append((z, lv, energy))
            self.weights[bands][q] = R.reduce(weight)
            if haze:
                held[bands][q] = self._evidence(R.reduce(fine), beta, self._powers(noise[bands], light[bands], F(1))[0], light[bands])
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

        R._in_order(work, self.n, take)
        for k, w in enumerate(self.weights):
            top = w.max(0)
            some = top > 0
            if k in held:
                most = np.maximum(held[k].max(0), F(1 / 16))
                exact = np.array([a.astype(np.float64) * R._haze_share(e, most) for a, e in zip(w, held[k])])
                top = exact.max(0)
                w[:] = np.divide(exact, top, out=np.zeros_like(exact), where=some)
            else:
                for a in w:
                    np.divide(a, top, out=a, where=some)
        told = self.w.about['thresholds']
        self.chosen = [None if told[k] is None or self.n < 2 else R._chosen(told[k], self.n, *(s[k] for s in sums)) for k in range(bands)]
        self.chosen.append(None if self.chosen[-1] is None else R.reduce(self.chosen[-1]))


if __name__ == '__main__':
    from mine import guard
    guard(6)
    m = Even(Kept(sys.argv[1]), sys.argv[2], *sys.argv[4:])
    np.save(sys.argv[3], light(m).astype('<f4'))
    print(sys.argv[1:], 'peak %.2f' % guard.peak)
