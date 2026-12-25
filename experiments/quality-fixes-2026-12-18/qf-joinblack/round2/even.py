"""The merge with planes held against each other at ONE exposure's noise: `Even(kept, times)`.
As the engine has it (pyramid-one-exposure.rs): at each site the noise is parted into what the plane's own exposure has at that light and what a shorter one adds; both are brought down the sizes;
detail is held against the first, after `times` the second is taken off it. A plane rebuilt from shots that moved has its own noise: what most of the plane has over the model.
    python -B even.py <window> <times> <out.npy>"""
from merge import *
from mine import GAIN, READ2                                                      # noqa: E402

F = np.float32
MODEL, OVER = (F(.5 * READ2), F(.5 * GAIN)), F(1.02)


class Even(R.Merge):
    def __init__(self, w, times, recipe=RECIPE):
        self.times = F(times)
        super().__init__(w, recipe)

    def _part(self, V, L):
        """A plane's noise in two: its own exposure's, and what a shorter one adds."""
        own = MODEL[0] + MODEL[1] * np.maximum(L, 0)
        bits = ((V / own).astype(F).view('<u4') + (1 << 16)) >> 17
        own = own * F(getattr(self.w, 'over', None) or np.uint32(np.bincount(bits.ravel()).argmax() << 17).view(F))
        more = np.where(V > OVER * own, V - own, F(0))
        return V - more, more

    def _first(self):
        """replay.Merge._first, but for the two parts of the noise."""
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
            noise, more_ = (R.gaussian(a, bands) for a in self._part(data[-1], light[0]))
            given, evidence, fine = [], None, None
            for k, lv in enumerate(R.differences(light)[:bands]):
                energy = R._smooth(lv * lv)
                power, more = beta[k] * np.maximum(noise[k], 0), beta[k] * np.maximum(more_[k], 0)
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
                    held[k][q] = self._evidence(fine, beta, np.maximum(noise[k], 0), light[k])
                given.append((z, lv, energy))
            self.weights[bands][q] = R.reduce(weight)
            if haze:
                held[bands][q] = self._evidence(R.reduce(fine), beta, np.maximum(noise[bands], 0), light[bands])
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
    m = Even(Kept(sys.argv[1]), sys.argv[2])
    np.save(sys.argv[3], light(m).astype('<f4'))
    print(sys.argv[1:], 'peak %.2f' % guard.peak)
