"""Part 4: the program of step 1 tried on three drawn stacks, with checks that must pass and that must fail. No kept window is opened, and no fold is made of one.

    python -B step1-drawn.py

1. An even skin, blur as a soft bell, small glints 36 planes behind it: the far planes make the fall. Asked: "holds".
2. The same with the glints 6 planes behind: a plane near the sharp pair makes the fall. Asked: "not the far planes".
3. The first drawing that was made: dark hollows in a lit skin, blur as a disc with a hard edge as true ones have, glints 14 planes behind. Told; its word is written down before.

A second drawing, an even skin with hard-edged discs and the glints 24 behind, was tried between and left: the far planes out brought back none of ten there either. The edge of a
glint's disc stands at another px in each plane near the pair, and those planes make a fall of their own from it."""
import sys

import fall as A                                                                # first: the guard of memory, the scratch folders and the look for a flag
import functools
import json
import time

import cv2
import numpy as np

import bench
import lot as L
import step1 as S

R = S.R


class Drawn:
    """A window whose planes a program draws, laid over the bench's made stack: 60 planes, an even dim skin at two depths, ten marks on it, and by each mark
    a small glint that is sharp `off` planes behind the skin. The engine never folded it, so it is held against the replay alone."""

    many, hollow, glint, seam = 60, 45, (30, -10), 20                           # planes; px round a mark; px from the mark; px

    def __init__(self, base, off, name, hard=False):
        self._base, self.folder, self.numbers, self.off, self.hard = base.wide, f'drawn-{name}', list(range(self.many)), off, hard
        self.skins, self.slope = ((28, 34), 1.6) if hard else ((12, 18), .8)     # their sharp planes; px of the disc, or of the bell, a plane
        self.frames = [{'beta': R.noise_gain(len(base.about['thresholds'])).tolist()}] * self.many
        self.high, self.across = self._base.shape
        rows, cols = [round(self.high * v) for v in (.13, .32, .68, .87)], [round(self.across * v) for v in (.16, .5, .84)]
        self.hollows = [(x, y) for y in rows for x in cols][:10]
        self.calm = [(round(self.across * x), round(self.high * y)) for y in (.13, .225, .32, .68, .775) for x in (.33, .67)]
        draw = np.random.default_rng(1229)
        i, j = np.mgrid[:self.high, :self.across].astype(np.float32)
        grain = sum(cv2.GaussianBlur(draw.standard_normal(i.shape, np.float32), (0, 0), s) * s * 2 for s in (.8, 3.))
        self.skin, self.spark = (1500 if hard else 400) * np.clip(1 + .18 * grain, .3, 2), np.zeros_like(i)
        for x, y in self.hollows:
            if hard:
                self.skin *= .04 + .96 * np.clip((np.hypot(j - x, i - y) - self.hollow) / 6 + .5, 0, 1)
            self.spark += (12000 if hard else 40000) * (np.hypot(j - x - self.glint[0], i - y - self.glint[1]) <= (5 if hard else 3))
        self.lower = np.clip((i - self.high / 2) / self.seam + .5, 0, 1)[..., None]

    def __getattr__(self, name):
        return getattr(self._base, name)

    @property
    def wide(self):
        return self

    @property
    def planes(self):
        return self

    def __getitem__(self, q):
        return self._base._stand(bench._picture(self, self._read(q)[:-1]))

    def depth(self, y):
        return self.skins[1] if y > self.high / 2 else self.skins[0]

    def blurred(self, a, planes):
        if not self.hard:
            return cv2.GaussianBlur(a, (0, 0), max(abs(planes) * self.slope, .5), borderType=cv2.BORDER_REFLECT)[..., None]
        r = max(abs(planes) * self.slope, .6)
        n = int(np.ceil(r)) + 1
        i, j = np.mgrid[-n:n + 1, -n:n + 1]
        k = np.clip(r + .5 - np.hypot(i, j), 0, 1).astype(np.float32)
        return cv2.filter2D(a, -1, k / k.sum(), borderType=cv2.BORDER_REFLECT)[..., None]

    @functools.lru_cache(None)                                                  # half a GB for the stack: every arm reads all planes again
    def _kept(self, q):
        """The twelve sites as a sensor would give them: with noise, in whole DN."""
        one, two = (self.blurred(self.skin, q - d) * np.float32((.45, 1, .5)) + self.blurred(self.spark, q - d - self.off) * np.float32((.3, 1, .6)) for d in self.skins)
        v = np.rot90(one * (1 - self.lower) + two * self.lower, -self.turn).astype(np.float32)
        data = np.array([v[dy::2, dx::2, c] for dx, dy, c in self.about['sites']])
        data += np.random.default_rng([7, q]).standard_normal(data.shape, np.float32) * np.sqrt(1.78 + .404 * np.maximum(data, 0))
        return np.uint16(np.clip(data + .5, 0, 65535))

    def _read(self, q):
        data = self._kept(q).astype(np.float32)
        light = .5 * (data[1] + data[2])
        return np.concatenate([data, (1.78 + .404 * light)[None] / 2]).astype(np.float32)     # the noise of the mean of two sites is half of one's


def opened(w):
    """The replay's merge of a drawn stack. There is no fold of the engine to hold it against: step 0 has done that on the kept window."""
    m = R.Merge(w, A.HAZE)
    total = m.total(m.levels)
    m.mine = m.engine = [m.shown(w, a) for a in (np.minimum(np.maximum(total, m.low), m.high), total)]
    R._last.clear()
    R._last[str(w.folder), tuple(sorted(A.HAZE.items()))] = m
    return m


def places_of(w):
    """The ten marks with the piece that falls there, and ten quiet places, by the rule of the lot."""
    a = bench.replay(w, A.HAZE, on='processor')
    X, Y = w.where(0, 0)
    under = ((a.low - a.total) > np.maximum(L.FALL, L.PART * a.low)).any(2)
    which = cv2.connectedComponentsWithStats(np.uint8(under), connectivity=8)[1]
    places = []
    for x, y in w.hollows:
        n = np.bincount(which[A.disc((x, y), (0, 0), under.shape, w.hollow) & under], minlength=2)
        if n.max() < L.LEAST:
            continue
        i, j = np.nonzero(which == n.argmax())
        k, d = int(np.hypot(i - np.median(i), j - np.median(j)).argmin()), w.depth(y)
        places.append({'x': int(j[k]) + X, 'y': int(i[k]) + Y, 'px': len(i), 'in': (i, j), 'role': 'lot', 'first': d, 'wrong': d + (32 if w.off == 36 else 20)})
    for x, y in w.calm:
        places.append({'x': x + X, 'y': y + Y, 'in': np.nonzero(A.disc((x, y), (0, 0), under.shape, A.MIDDLE)), 'role': 'quiet', 'first': w.depth(y)})
    return places


def main():
    s, good = bench.made_stack(), {}
    base = bench.window(s.stack, at=s.places['pit'], size=200, store=s.store)
    for name, off, asked, hard in (("far", 36, "holds", False), ("near", 6, "not the far planes", False), ("hard", 14, "not the far planes", True)):
        Drawn._kept.cache_clear()
        w, t = Drawn(base, off, name, hard), time.time()
        m = opened(w)
        every = range(m.bands + 1)

        def go(**k):
            return bench.replay(w, A.HAZE, on='processor', **k)
        print(f'THE DRAWN STACK, {name.upper()}: THE GLINT {off} PLANES OFF', w.shape, 'planes', m.n, 'sizes', w.sizes, '; chooses, the mean of each size', [None if c is None else round(float(c.mean()), 2) for c in m.chosen], round(time.time() - t), 's')
        places = places_of(w)
        print('marks where the sum falls under every plane', sum(p['role'] == 'lot' for p in places), 'px', [p['px'] for p in places if 'px' in p])
        if name == 'far':
            same = go(vote=lambda h: {s: h.weights[s] for s in every}, choose=lambda h: {s: 1. if c is None else c for s, c in enumerate(h.chosen)})
            good["the engine's own weights through my road move nothing: under .02 DN"] = float(np.abs(same.total - same._m.today_total(w)).max()) < .02
            flat = go(vote=lambda h: {s: (lambda q, z=h.weights[s][0]: np.full(z.shape, float(q in (w.skins[0], w.skins[0] + 1)))) for s in every}, choose=S.chosen)
            good['two planes alone give those two planes: under .05 DN'] = float(np.abs(flat.total - (w[w.skins[0]] + w[w.skins[0] + 1]) / 2).max()) < .05
            a = go(vote=lambda h: S.only(h, places[:1], S.FAR), choose=S.chosen)
            good['the sizes put together again are the whole, to the bit'] = bool(np.array_equal(m.shown(w, m.total([a._levels[s] for s in every])), a.total))
            del same, flat, a
        today, rows, crops, same = S.run(w, places, A.HAZE, S.FAR)
        said = S.word(rows, same)
        for t in rows:
            print('  ', t['role'], json.dumps({k: v for k, v in t.items() if k not in ('role', 'the rule')}))
        print('   the rule at the first', json.dumps(rows[0]['the rule']))
        print('THE WORD:', said, '; asked:', asked)
        good[f'the glint {off} planes off: the word is "{asked}"' + (" (told)" if hard else "")] = said.startswith(asked) or said
        good[f'the glint {off} planes off: the choice by green once more, to the bit'] = same
        good[f'the glint {off} planes off: the account adds up at every place'] = all(S.adds_up(t) or abs(t['account']['the account adds up to'] - t['account']['missing green, mean']) < .02 for t in rows)
        if name == 'far' and rows[0]['role'] == 'lot':
            spoilt = json.loads(json.dumps(rows[0]))
            spoilt['account']['the account adds up to'] *= 1.03
            good['an account spoilt by 3 in 100 is refused'] = not S.adds_up(spoilt)
            f, g = A.OUT / 'drawn-step3.json', A.OUT / 'drawn-step1.json'
            f.unlink(missing_ok=True)
            got = S.by_red(w, today, [p for p in places if p['role'] == 'lot'], A.HAZE)
            good["red's noise: the straight line fits green's to 1 in 1,000"] = max(v for k, v in got.items() if k != 'places') < .001
            S.seal(f, got, same)
            g.write_text(json.dumps({'places': rows}), 'utf-8')
            S.red(f, g)
    p, o = np.float64([100, 200, 90]), np.float64([40, 60, 30])
    good['comes back: the pair, yes; the old sum, 1.3 of the pair, red alone still lacking, no'] = [S.back(p, o, v) for v in (p, o, 1.3 * p, p * [.7, 1, 1])] == [True, False, False, False]
    good['the answers of step 3'] = [S.answered(p, o, v) for v in (p - (p - o) * .9, p * [.5, .8, 1], p * [.95, .5, 1])] == [S.THING, S.CHOICE, 'both or between']

    def fake(n, far, near=0, quiet=0., share=.9, bare=0, up=1., wrong=0):
        def arm(k):
            return {a: {'comes back': k < c, 'moved by': quiet} for a, c in ((S.OUT, far), (S.NEAR, near), (S.WRONG, wrong), (S.BARE, bare))}
        return [{'x': 0, 'y': k, 'role': 'lot', 'wrong': 1, 'account': {'far planes': share, 'the account adds up to': up, 'missing green, mean': 1.}, 'arms': arm(k)} for k in range(n)] + [{'x': 0, 'y': 0, 'role': 'quiet', 'arms': arm(99)}]
    print('the words on made-up counts:')
    words = [S.word(f, True).split(':')[0] for f in (fake(10, 8), fake(10, 8, bare=3), fake(10, 7), fake(10, 4), fake(10, 9, share=.4), fake(10, 9, near=3), fake(10, 9, quiet=.03), fake(9, 9), fake(10, 9, up=1.02), fake(10, 0, wrong=10), fake(10, 9, wrong=3))]
    good['the words follow the bars'] = [v.split(';')[0] for v in words] == ['holds', 'holds', 'part of the cause', 'not the far planes', 'cannot tell', 'cannot tell', 'cannot tell', 'STOP', 'cannot tell', 'not the far planes', 'not told apart'] or words
    for k, v in good.items():
        print('PASSES' if v is True else 'FAILS ', k, '' if v is True else v)
    print('THE PROGRAM:', 'may be used' if all(v is True for v in good.values()) else 'STOP')


if __name__ == '__main__':
    main()
    A.peak()
