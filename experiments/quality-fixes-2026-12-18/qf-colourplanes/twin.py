"""The twin that decides, part 4 a and b of pass-lines.md, and which rule may go to an animal: on drawn scenes, in numpy. No program is started and no animal is read.

The noise is made first and the planes are chosen by it afterwards. What comes out is held against the merge of the same planes without noise by the same weights, so noise that elects
itself is counted. The gate's thresholds are those of a kept window's list of settings (window.json), for a stack of as many planes.

Run: python -B twin.py <window.json> [window]"""
import json
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import pathlib

import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'scripts')]
import measure as m
import trial

F = np.float32
NOISE, GROUND, DARK = (1.7796, .404), F([800, 1500, 1000]), F([20, 30, 15])
WHITE = F([1.78, 1, 2.57])                      # the reader's figures for the beetle
SHARE = 'window' if 'window' in sys.argv[2:] else 'made'     # what the merge is told of green's noise at the four finest sizes: as the kept window says it, or as it is in the made noise
TILE, STEP, EDGE = 128, 192, 32                 # px
BLURS = {.37: 2, .43: 2, .86: 1}                # px of blur for each plane away, one for each animal: planes by which red is sharp before green in the hard tile
STRENGTHS, NAMES, LIMIT = (6, 12, 24, 100), ('red', 'green', 'blue'), 1.10
UNIT = [g * g * m.left(m.GRAIN[1]) for g in m.GRAIN[0]]
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}


def soft_noise(lot, shape):
    """The grain of a placed plane at a noise of 1: .8, .6, .75, soft by .35 px."""
    a = lot.standard_normal(shape, F)
    dot = np.zeros((21, 21), F)
    dot[10, 10] = 1
    return m.blur(a, m.GRAIN[1]) / F(np.sqrt((m.blur(dot, m.GRAIN[1]) ** 2).sum())) * F(m.GRAIN[0])


class Tile:
    """`t`: the strength in each colour; `sharp`: the sharp plane of each colour; `times`: the light of each colour over the ground."""

    def __init__(self, row, col, t, sharp, seed, times=(1, 1, 1), rate=.43):
        self.rate = rate
        self.y, self.x, self.t, self.sharp, self.times = EDGE + 32 + STEP * row, EDGE + 32 + STEP * col, t, sharp, F(times)
        a = cv2.GaussianBlur(np.random.default_rng(seed).standard_normal((TILE + 64, TILE + 64)).astype(F), (0, 0), 1)
        self.texture = a / np.sqrt((m.fine(a)[32:-32, 32:-32] ** 2).mean())
        self.cut = np.s_[self.y:self.y + TILE, self.x:self.x + TILE]

    def lay(self, light, k):
        for c in range(3):
            base = light[self.cut][..., c] * self.times[c]
            if self.t[c]:
                a = m.blur(self.texture, min(self.rate * abs(k - self.sharp[c]), 12))[32:-32, 32:-32]
                base = base + a * F(np.sqrt(self.t[c] * UNIT[c])) * np.sqrt(F(NOISE[0]) + F(NOISE[1]) * base)
            light[self.cut][..., c] = base


class Made:
    """A stack that a program drew, in the form that trial.Rule takes for a window. `_read(q)` has noise, `clean(q)` has none; both are the merge's own sites."""

    def __init__(self, settings, tiles, shape, ground, seed):
        about = {k: settings[k] for k in ('merge', 'thresholds', 'sites', 'planes')}
        self.tiles, self.ground, self.seed, self.shape = tiles, ground, seed, shape
        self.about, self.wide, self.turn = {**about, 'rect': [0, 0, shape[1] // 2, shape[0] // 2]}, self, 0
        n = len(settings['frames'])
        self.numbers, self.sizes = list(range(n)), [2 << k for k in range(len(about['thresholds']) + 1)]
        self.frames = [{'plane': k, 'beta': settings['frames'][k]['beta'] if SHARE == 'window' else self._share(about)} for k in range(n)]

    def _share(self, about, kept={}):
        """What each of the four finest sizes holds of green's noise, over the variance that the merge is told: as the engine measures it, on made noise."""
        if not kept:
            a = soft_noise(np.random.default_rng(99), (1024, 1024, 3))[..., 1]
            luma = .5 * (a[0::2, 1::2] + a[1::2, 0::2])
            kept['beta'] = [float((lv ** 2).mean() / .5) for lv in trial.r.differences(trial.r.gaussian(luma, 4))[:4]]
        return kept['beta']

    def light(self, k):
        out = np.ones((*self.shape, 3), F) * self.ground
        for tile in self.tiles:
            tile.lay(out, k)
        return out

    def _sites(self, p):
        return np.array([p[dy::2, dx::2, c] for dx, dy, c in self.about['sites']])

    def _read(self, k):
        p = self.light(k)
        p = p + soft_noise(np.random.default_rng([self.seed, k]), p.shape) * np.sqrt(F(NOISE[0]) + F(NOISE[1]) * p)
        s = self._sites(p)
        return np.concatenate([s, .5 * (F(NOISE[0]) + F(NOISE[1]) * np.maximum(.5 * (s[1] + s[2]), 0))[None]])

    def clean(self, k):
        return self._sites(self.light(k))

    def _stand(self, a):
        return a


def bands(noise):
    """[what, band] -> the root mean square of each cell. The two differences after the white balance."""
    v = noise * WHITE
    out = {}
    for name, a in [*((c, v[..., q]) for q, c in enumerate(NAMES)), ('red less green', v[..., 0] - v[..., 1]), ('blue less green', v[..., 2] - v[..., 1])]:
        a = np.ascontiguousarray(a, F)
        out[name, 'fine'], out[name, 'coarse'] = (np.sqrt(m.cells(b * b)) for b in (m.fine(a), m.blur(a, 4) - m.blur(a, 16)))
    return out


def run(made, way, recipe, own=trial.OWN):
    """(the merge, its noise by bands, at each size the share of samples where planes are chosen)."""
    one = trial.Rule(made, recipe, way, NOISE, own)
    noise = one.shown(made, one.total(one.levels) - one.total(one.merged(planes=made.clean)))
    opens = [np.where(w.max(0) > 0, 1 if b is None else b, 0) for w, b in zip(one.weights, one.chosen)]
    return one.light(), bands(noise), opens


def inner(shape):
    """Cells that lie 32 px or more from the picture's edge."""
    here = np.zeros([s // m.CELL for s in shape], bool)
    here[2:-2, 2:-2] = True
    return here


def held(mine, today, where, other=None):
    """The worst of all bands: the greatest ratio at the median cell and at the 99th of 100, and every one over the limit in words."""
    worst, over = [0, 0], []
    for key in mine:
        for q, share in enumerate((50, 99)):
            ratio = np.percentile(mine[key][where], share) / np.percentile(today[key][where if other is None else other], share)
            worst[q] = max(worst[q], ratio)
            if ratio > LIMIT:
                over.append(f'{key[0]}, {key[1]}, {"median" if q == 0 else "99th"} {ratio:.2f}')
    return worst, over


def open_ground(settings, recipe):
    """Line a: ground with nothing on it, lit and dark."""
    met = {}
    for name, ground in (('lit', GROUND), ('dark', DARK)):
        made = Made(settings, [], (576, 576), ground, 41)
        where, today, opened = inner(made.shape), None, None
        for way, own, label in (('today', trial.OWN, 'today'), ('strongest', trial.OWN, 'strongest'), ('sum', trial.OWN, 'sum'),
                                ('strongest', [trial.OWN[0] / 2, *trial.OWN[1:]], 'MUST FAIL: strongest, red told half its noise')):
            _, mine, opens = run(made, way, recipe, own)
            if today is None:
                today, opened = mine, opens
            worst, over = held(mine, today, where)
            met[name, label] = not over
            print(f'   {name:4} {label:46} worst over today: median {worst[0]:.3f}, 99th of 100 {worst[1]:.3f}; chooses planes, by size, % '
                  + ' '.join(f'{100 * o.mean():.1f}' for o in opens))
            for line in over[:8]:
                print('          over 1.10:', line)
    return met


def scene(settings, recipe, rate):
    """Line b, what each rule keeps at four strengths, and the two hard tiles."""
    n, lot = len(settings['frames']), np.random.default_rng(29)
    tiles, kinds = [], []
    for c in range(3):
        for q, t in enumerate(STRENGTHS):
            k = int(lot.integers(20, n - 20))
            tiles.append(Tile(c, q, [t if v == c else 0 for v in range(3)], [k] * 3, 100 + 10 * c + q, rate=rate))
            kinds.append((NAMES[c], t))
    k = int(lot.integers(20, n - 20))
    tiles += [Tile(3, 0, (0, 6, 0), [k] * 3, 200, (3, 1, 3), rate), Tile(3, 1, (24, 24, 24), [k - BLURS[rate], k, k], 201, rate=rate)]
    kinds += [('green under bright red and blue', 6), ('grey, red sharp before green', 24)]
    made = Made(settings, tiles, (2 * EDGE + 4 * STEP, 2 * EDGE + 4 * STEP), GROUND, 42)
    rows, cols = (np.arange(s // m.CELL) * m.CELL for s in made.shape)

    def ring(tile):
        """Whole cells outside a tile and within 32 px of it."""
        near = lambda a, at: (a >= at - 32) & (a + m.CELL <= at + TILE + 32)
        off = lambda a, at: (a + m.CELL <= at) | (a >= at + TILE)
        return (near(rows, tile.y)[:, None] & near(cols, tile.x)) & (off(rows, tile.y)[:, None] | off(cols, tile.x))
    told, noises = {}, {}
    for way in trial.WAYS:
        light, noises[way], _ = run(made, way, recipe)
        got = m.fine(m.steady(light, *NOISE))
        told[way] = []
        for tile in tiles:
            row = []
            for c in range(3):
                if tile.t[c]:
                    truth = m.fine(m.steady(made.light(tile.sharp[c]), *NOISE))[..., c]
                    cut = tuple(slice(s.start + 16, s.stop - 16) for s in tile.cut)
                    row.append(float((got[cut][..., c] * truth[cut]).sum() / (truth[cut] ** 2).sum()))
            told[way].append(row)
    print(f'   kept of what is drawn, against the truth{"":22}' + ''.join(f'{w:>22}' for w in trial.WAYS))
    for q, kind in enumerate(kinds):
        print(f'      {kind[0]:34} t {kind[1]:4}' + ' ' * 18 + ''.join(f'{" ".join(f"{v:.3f}" for v in told[w][q]):>22}' for w in trial.WAYS))
    met = {}
    for way in trial.WAYS[1:]:
        fails = []
        for q in (*range(4), *range(8, 12)):                                    # beside red or blue drawing: against today's beside green of the same strength
            worst, over = held(noises[way], noises['today'], ring(tiles[q]), ring(tiles[4 + q % 4]))
            print(f'   {way:10} ground beside {kinds[q][0]:5} t {kinds[q][1]:4}: worst over today\'s beside green: median {worst[0]:.3f}, 99th {worst[1]:.3f}')
            fails += over
        for q in range(4, 8):
            worst, over = held(noises[way], noises['today'], ring(tiles[q]))
            print(f'   {way:10} ground beside green t {kinds[q][1]:4}: worst over today\'s there: median {worst[0]:.3f}, 99th {worst[1]:.3f}')
            fails += over
        keeps = all(told[way][q][0] >= .9 for q in (2, 3, 10, 11)) and all(told[way][q][0] >= .98 * told['today'][q][0] for q in range(4, 8))
        hard = told[way][12][0] >= .98 * told['today'][12][0] and told[way][13][1] >= .98 * told['today'][13][1]
        met[way] = dict(noise=not fails, keeps=keeps, hard=hard, worst=min(told[way][q][0] for q in (0, 1, 8, 9)))
    return met


if __name__ == '__main__':
    settings = json.loads(pathlib.Path(sys.argv[1]).read_text('utf-8'))
    print(len(settings['frames']), 'planes; green\'s noise at the four finest sizes', np.round(Made(settings, [], (64, 64), GROUND, 0)._share(0), 4),
          'and in the kept window', np.round(settings['frames'][0]['beta'], 4), '; the merge is told that of the', SHARE)
    good, worst, blind = {w: True for w in trial.WAYS[1:]}, {w: {} for w in trial.WAYS[1:]}, False
    for name, recipe in (('without the haze switch', {}), ('with it', HAZE)):       # the kept windows have both kinds, and one rule goes to every animal: it must hold in both
        print(f'\n{name.upper()}\n a. open ground')
        a = open_ground(settings, recipe)
        for g in ('lit', 'dark'):
            passes = a[g, 'MUST FAIL: strongest, red told half its noise']
            blind |= passes
            print(f'   the input that must fail, {g} ground:', 'PASSES, so the line is blind' if passes else 'fails, as it must')
        for rate in BLURS:
            print(f' b. beside drawing, and what is kept, at {rate} px a plane')
            b = scene(settings, recipe, rate)
            for way in trial.WAYS[1:]:
                line_a = a['lit', way] and a['dark', way]
                good[way] &= line_a and b[way]['noise'] and b[way]['keeps'] and b[way]['hard']
                worst[way][name, rate] = b[way]['worst']
                print(f'   {way:10} line a {"met" if line_a else "NOT MET"}, line b {"met" if b[way]["noise"] else "NOT MET"}, keeps enough {"yes" if b[way]["keeps"] else "NO"}, '
                      f'the hard tiles {"met" if b[way]["hard"] else "NOT MET"}; its worst at 6 and 12: {b[way]["worst"]:.3f}')
    print('\nits worst step at 6 and 12, by recipe and blur')
    for way, its in worst.items():
        print(f'   {way:10} {np.round(list(its.values()), 3).tolist()}; every line met everywhere: {"yes" if good[way] else "NO"}')
    left = [w for w in good if good[w]]
    print('THE RULE THAT GOES TO THE ANIMALS:', 'none, for the line for noise is blind' if blind else max(left, key=lambda w: min(worst[w].values())) if left else 'none; the trial ends here')
