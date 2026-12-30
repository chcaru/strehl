"""Step 1 of the lead in green (reviews/lines-read.md, fourth section, D): a grey texture of known truth in one cut of a kept window, one arm for each cause.

NOT RUN. It waits for step 0's numbers and for the root's word. In numpy, with the lane's own Cut and Rule; the window is read only, no program and no card is used.

Run: python -B texture.py <file of count.py> <folder of its window> <the animal's disc, px a plane>

T, what gets through: the planes are chosen WITH the texture. Then, by the same weights, the merge with it less the merge without it, before the clamp, against the texture as it is when
sharp: the slope of the one on the other in the 16 px cell in its middle, in detail of 3 to 8 px. For given weights the merge is linear, so T has no noise in it and no doubt about the shot.

What the reader left open, chosen here before any run:
- the cut is 1024 px, at the multiple of 256 where the scarcer of the two kinds of place has most cells;
- places are 64 px apart or more; the texture is 24 px wide with a soft rim, alike in red, green and blue, and sharp in one whole plane;
- half lie on open ground: no colour at 4, and no green of 16 within 64 px. Half lie beside drawing: no colour at 4, green of 16 within 32 px. Of these every second one is sharp at
  the plane of that green, 2 planes more or less, and the others are sharp more than 8 planes from it. The haze arm is told on both together, for that is the reader's word, and apart;
- "today" is the merge with the haze rule on, as the clean window has it;
- a limit is asked of the mean over the places; fewer than 8 places of a kind: no word."""
import copy
import json
import pathlib
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'scripts')]
import lead
import measure as m
import trial
import twin

F = np.float32
SIDE, SEED, APART, PATCH, SPREAD = 1024, 29, 4, 48, 12          # px; the lot; cells; px of a place that may change; px of blur from where the texture is taken as gone
T, FEWEST = (6, 12, 24, 100), 8
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
LINE_H = (.39, .47, .45, .45)                                   # 1.3 times the bench's share of noise over the engine's, at the four finest sizes: the beetle's own, and for no other animal
OPEN, SAME, OTHER = 0, 1, 2
KINDS = 'open ground', 'beside, same depth', 'beside, other depth'


class Arm(trial.Rule):
    """Today's rule, told `times` its noise figure at the finest sizes."""

    def __init__(self, cut, recipe, noise, times=(1, 1, 1, 1)):
        self.times = times
        super().__init__(cut, recipe, 'today', noise)

    def _beta(self, q):
        its = super()._beta(q)
        return [F(v * t) for v, t in zip(its, self.times)] + its[len(self.times):]


def opened(rule):
    """The same weights, with every test forced open."""
    out = copy.copy(rule)
    out.chosen = [None] * len(rule.chosen)
    out.levels = out.merged()
    return out


class Planted(trial.Cut):
    """The cut with the texture in it. `its`: (i, j, plane, t, kind), cells of the lying cut."""

    def __init__(self, w, x, y, its, disc, noise):
        super().__init__(w, x, y, SIDE)
        self.its, self.noise, self.near = its, noise, {}
        lot = np.random.default_rng(SEED)
        unit = [g * g * m.left(m.GRAIN[1]) for g in m.GRAIN[0]]
        far = np.maximum(np.abs(np.arange(96) - 47.5) - 8, 0) / 4
        rim = np.cos(np.minimum(far, 1) * np.pi / 2) ** 2
        middle, cell = np.s_[24:72, 24:72], np.s_[40:56, 40:56]
        self.soft = []
        for _, _, u, t, _ in its:
            a = m.blur(lot.standard_normal((96, 96), F), 1.) * F(rim[:, None] * rim)
            sharp, beside = m.fine(a), m.fine(m.disc(a, disc))
            a *= F(np.sqrt(t / float((sharp * beside)[cell].mean())))
            self.soft.append({k: m.disc(a, disc * abs(k - u))[middle] for k in range(len(w.numbers)) if disc * abs(k - u) <= SPREAD})
            self.near[len(self.near)] = float((beside[cell] ** 2).mean() / (sharp[cell] ** 2).mean())
        self.root = np.sqrt(F(unit))
        self.lots = {}

    def base(self, k):
        """Placed plane k of the cut, lying, [y, x, red green blue]."""
        w = self.whole_window
        a = np.rot90(np.asarray(w.planes[k]), -w.turn)
        return np.asarray(a[2 * self.y:2 * (self.y + self.h), 2 * self.x:2 * (self.x + self.w)], F)

    def added(self, k):
        """What the texture adds to plane k: {place: [48, 48, 3]}, of the plane's own light there."""
        if k not in self.lots:
            some, p, (dark, slope) = [q for q, s in enumerate(self.soft) if k in s], None, self.noise
            out = {}
            for q in some:
                p = self.base(k) if p is None else p
                i, j = self.its[q][:2]
                light = p[i * 16 - 16:i * 16 + 32, j * 16 - 16:j * 16 + 32]
                v = m.steady(light, dark, slope)
                out[q] = np.float16((np.maximum(v + self.soft[q][k][..., None] * self.root, 0) ** 2 - v ** 2) * F(slope / 4))
            self.lots[k] = out
        return self.lots[k]

    def canvas(self, k):
        out = np.zeros((2 * self.h, 2 * self.w, 3), F)
        for q, a in self.added(k).items():
            i, j = self.its[q][:2]
            out[i * 16 - 16:i * 16 + 32, j * 16 - 16:j * 16 + 32] = a
        return out

    def plain(self, k):
        return super()._read(k)

    def _read(self, k):
        data = np.array(self.plain(k), F)
        if self.added(k):
            add = self.canvas(k)
            more = np.array([add[dy::2, dx::2, c] for dx, dy, c in self.about['sites']], F)
            data[:-1] += more
            data[-1] = np.maximum(data[-1] + F(self.noise[1] / 4) * (more[1] + more[2]), 0)     # half a shot's variance of the mean of two greens
        return data

    def truth(self):
        """The texture as it is when sharp, each at its own plane's light: [y, x, 3], lying."""
        out = np.zeros((2 * self.h, 2 * self.w, 3), F)
        for q, (i, j, u, *_) in enumerate(self.its):
            out[i * 16 - 16:i * 16 + 32, j * 16 - 16:j * 16 + 32] = self.added(u)[q]
        return out


def pair(rule, cut):
    """The ceiling: at each place only the plane where the texture is sharp and the next one, each weighing what it holds, to the engine's own power; every test open."""
    out = copy.copy(rule)
    at = np.array([(i * 8 + 4, j * 8 + 4) for i, j, *_ in cut.its], F)
    y, x = np.indices(rule.shapes[0], dtype=F)
    nearest, least = np.zeros(y.shape, int), np.full(y.shape, np.inf, F)
    for q, (a, b) in enumerate(at):
        d = (y - a) ** 2 + (x - b) ** 2
        here = d < least
        nearest[here], least[here] = q, d[here]
    planes, other = np.array([a[2] for a in cut.its])[nearest], np.array([cut.near[q] for q in range(len(cut.its))], F)[nearest]
    out.weights = []
    for k, w in enumerate(rule.weights):
        p, e = planes[::1 << k, ::1 << k], other[::1 << k, ::1 << k] ** rule.powers[min(k, len(rule.powers) - 1)]
        mine = np.zeros(w.shape, F)
        for q in range(len(mine)):
            mine[q] = np.where(p == q, F(1), np.where(p == q - 1, e, F(0)))
        out.weights.append(mine)
    out.chosen = [None] * len(rule.chosen)
    out.levels = out.merged()
    return out


def through(rule, cut, truth):
    """T of green in each place's middle cell."""
    with_it = rule.total(rule.levels)
    less = rule.total(rule.merged(planes=lambda q: cut.plain(q)[:-1]))
    got = cut.lying_picture(rule, with_it - less)[..., 1]
    a, b = m.fine(np.ascontiguousarray(got, F)), m.fine(np.ascontiguousarray(truth[..., 1], F))
    up, have = m.cells(a * b), m.cells(b * b)
    return np.array([up[i, j] / have[i, j] for i, j, *_ in cut.its])


def lying_picture(self, rule, sites):
    return np.rot90(rule.shown(self, sites), -self.turn)


Planted.lying_picture = lying_picture


def places(file, w):
    """(x, y of the cut in px, lying; the places)."""
    with np.load(file) as z:
        best, sharp, asked, inside = (z[k] for k in ('best', 'sharp', 'why', 'why'))
        best, sharp, asked, inside = best[..., :3], sharp[..., 1].astype(int), asked[..., 1] == 0, inside[..., 1] != 2
    with np.load(pathlib.Path(file).with_suffix('.drawing.npz')) as z:
        bright = z['bright'].any(0)
        n = int(z['n'])
        noise = tuple(float(v) for v in z['noise'])
    turn = lambda a: np.rot90(a, -w.turn)
    best, sharp, asked, inside, bright = map(turn, (best, sharp, asked, inside, bright))
    _, _, wide, high = w.about['rect']
    assert (2 * high, 2 * wide) == (16 * best.shape[0], 16 * best.shape[1]), 'the cells do not end where the window ends'
    strong = asked & (best[..., 1] >= 16)
    import cv2
    near = lambda r: cv2.dilate(np.uint8(strong), np.ones((2 * r + 1,) * 2, np.uint8)) > 0
    bare = (best < 4).all(2) & inside & ~bright
    ground, beside = bare & ~near(4), bare & near(2)
    s, step, found = SIDE // 16, 16, []
    for a in range(0, best.shape[0] - s + 1, step):
        for b in range(0, best.shape[1] - s + 1, step):
            cut = np.s_[a + 2:a + s - 2, b + 2:b + s - 2]
            found.append((min(ground[cut].sum(), beside[cut].sum()), -a, -b))
    many, a, b = max(found)
    a, b = -a, -b
    lot, free, its = np.random.default_rng(SEED), np.zeros((s, s), bool), []
    free[2:-2, 2:-2] = True
    cut = np.s_[a:a + s, b:b + s]
    line = [list(np.argwhere(v[cut])[lot.permutation(int(v[cut].sum()))]) for v in (ground, beside)]
    planes, strong = sharp[cut], strong[cut]
    count = [0, 0]
    while line[0] or line[1]:
        side = 0 if line[0] and (count[0] <= count[1] or not line[1]) else 1
        i, j = line[side].pop()
        if not free[i, j]:
            continue
        free[max(i - APART + 1, 0):i + APART, max(j - APART + 1, 0):j + APART] = False
        kind, u = OPEN, int(lot.integers(m.FAR, n - 1 - m.FAR))
        if side:
            y, x = np.nonzero(strong[max(i - 2, 0):i + 3, max(j - 2, 0):j + 3])
            here = [int(v) for v in planes[max(i - 2, 0):i + 3, max(j - 2, 0):j + 3][y, x]]
            if not here:
                continue
            its_plane = here[int(lot.integers(len(here)))]
            kind = SAME if count[1] // len(T) % 2 == 0 else OTHER
            if kind == SAME:
                u = int(np.clip(its_plane + lot.integers(-2, 3), 1, n - 3))
            else:
                far = [k for k in range(m.FAR, n - 1 - m.FAR) if abs(k - its_plane) > m.REACH]
                u = far[int(lot.integers(len(far)))]
        its.append((int(i), int(j), u, T[count[side] % len(T)], kind))
        count[side] += 1
    print(f'the cut lies at {16 * b}, {16 * a}, lying; {many} cells of the scarcer kind; {len(its)} places:',
          {f'{KINDS[k]}, t {t}': sum(p[4] == k and p[3] == t for p in its) for k in range(3) for t in T})
    return 16 * b, 16 * a, its, noise


def word(gain, confirms, refutes):
    return 'no word, too few places' if np.isnan(gain) else 'confirms it' if gain >= confirms else 'refutes it' if gain < refutes else 'open'


def noises(settings, arms):
    """The noise of each arm over today's, on made ground where it elects itself: twin.py's own scene, told the window's shares."""
    twin.SHARE = 'window'
    print('\nNOISE that elects itself, over today\'s; the limit is 1.10')
    for name, ground in (('lit', twin.GROUND), ('dark', twin.DARK)):
        made = twin.Made(settings, [], (576, 576), ground, 41)
        where, today = twin.inner(made.shape), None
        for label, recipe, times, force in arms:
            rule = Arm(made, recipe, twin.NOISE, times)
            rule = opened(rule) if force else rule
            its = twin.bands(rule.shown(made, rule.total(rule.levels) - rule.total(rule.merged(planes=made.clean))))
            today = its if today is None else today
            worst, _ = twin.held(its, today, where)
            print(f'   {name:4} {label:34} median {worst[0]:.3f}, 99th of 100 {worst[1]:.3f}')


def main(file, folder, disc):
    from bench import Window
    w = Window(folder).wide
    x, y, its, noise = places(file, w)
    cut = Planted(w, x, y, its, float(disc), noise)
    p, data = cut.base(0), cut.plain(0)
    apart = max(float(np.abs(p[dy::2, dx::2, c] - data[q]).max()) for q, (dx, dy, c) in enumerate(cut.about['sites']))
    assert apart < 1, f'the placed planes and the merge\'s own samples part by {apart} steps'
    truth, t, kind = cut.truth(), np.array([a[3] for a in its]), np.array([a[4] for a in its])
    got = {}

    def ask(label, rule):
        got[label] = through(rule, cut, truth)
        print(f'   {label:34}' + ' '.join(f'{np.mean(got[label][(t == s) & where]):7.3f}' for where in (kind == OPEN, kind > OPEN) for s in T), flush=True)

    print('\nT of green, the mean over the places: open ground at t', T, ', then beside drawing')
    today = Arm(cut, HAZE, noise)
    ask('today, haze rule on', today)
    ask('only the pair of sharp planes', pair(today, cut))
    ask('the tests forced open', opened(today))
    light = np.array(today.light())
    del today
    figure = Arm(cut, HAZE, noise, LINE_H)
    ask('the noise figure of line h', figure)
    ask('both', opened(figure))
    del figure
    ask('haze rule off', Arm(cut, {}, noise))
    ask('MUST FAIL: four times the noise', Arm(cut, HAZE, noise, (4, 4, 4, 4)))
    twice = got['today, haze rule on']
    mean = lambda label, s, where=slice(None): (lambda v: float(v.mean()) if len(v) >= FEWEST else np.nan)(got[label][(t == s) & (kind >= 0 if isinstance(where, slice) else where)])

    print('\nTHE CAUSES, by the reader\'s limits')
    top = [mean('only the pair of sharp planes', s) for s in T]
    print('   the ceiling, .90 or more at each t:', np.round(top, 3).tolist(), 'holds' if min(top) >= .9 else 'THE STEP IS BROKEN')
    for label, name, confirms, refutes, at in (('the tests forced open', 'the gate', .15, .05, (6, 12)), ('the noise figure of line h', 'the noise figure', .15, .08, (6,))):
        gain = [mean(label, s) - mean('today, haze rule on', s) for s in at]
        print(f'   {name}: higher by {np.round(gain, 3).tolist()} at {at}:', word(min(gain), confirms, refutes if max(gain) < refutes else -np.inf))
    both = [mean('both', s) for s in (6, 12)]
    print('   the averaging of near planes: both give', np.round(both, 3).tolist(), 'at 6 and 12:', *('confirms it' if v < .8 else 'refutes it' for v in both))
    for s in (6, 12):
        for where, name in ((kind > OPEN, 'beside drawing'), (kind == SAME, '  same depth'), (kind == OTHER, '  other depth')):
            gap = mean('haze rule off', s, kind == OPEN) - mean('haze rule off', s, where)
            back = mean('today, haze rule on', s, where) - mean('haze rule off', s, where)
            print(f'   coarse sizes of a strong neighbour, t {s}, {name}: {gap:.3f} lower than on open ground with the rule off, the rule gives back {back:.3f}:',
                  'no word, too few places' if np.isnan(gap) else 'confirms it' if gap >= .15 and back >= gap / 2 else 'refutes it' if gap < .05 else 'open')
    d = m.Drawing(lambda k: np.ascontiguousarray(np.rot90(cut.base(k) + cut.canvas(k), cut.turn)), len(w.numbers), noise)
    up = d.times(light)
    lying = lambda a: np.rot90(a, -cut.turn)
    up, have, asked = lying(up[..., 1]), lying(d.have[..., 1]), lying(d.asked[..., 1])
    print('\nTHE MEASURE: the lane\'s `kept` on the same cells, over T; within .90 to 1.10 it is right')
    for s in T:
        here = [q for q, a in enumerate(its) if a[3] == s and asked[a[0], a[1]]]
        if len(here) >= FEWEST:
            kept = sum(up[its[q][0], its[q][1]] for q in here) / sum(have[its[q][0], its[q][1]] for q in here)
            print(f'   t {s}: kept {kept:.3f}, T {twice[here].mean():.3f}, over it {kept / twice[here].mean():.3f}, {len(here)} cells')
    a = lead.faint(file)
    print('\nTHE ANIMAL: green in place, step 0, against T beside drawing at the same depth; .15 lower says placement or relief, within .10 not')
    for (low, high), s in zip(lead.FAINT, (6, 12)):
        here = a['asked'] & (a['best'] >= low) & (a['best'] < high) & (a['place'] == 0)
        print(f'   t {low} to {high}: the animal keeps {a["up"][here].sum() / a["have"][here].sum():.3f}, T at {s} is {mean("today, haze rule on", s, kind == SAME):.3f}')
    fails = [mean('MUST FAIL: four times the noise', s) < mean('today, haze rule on', s) for s in (6, 12)]
    print('\nthe input that must fail keeps less at 6 and 12:', fails)
    bare = Planted(w, x, y, [(*p[:3], 0, p[4]) for p in its[:4]], float(disc), noise)
    print('a texture of nothing adds, at most, in its own planes:', max(float(np.abs(v).max()) for p in its[:4] for v in bare.added(p[2]).values()))
    del d, light
    settings = json.loads((pathlib.Path(folder) / 'window.json').read_text('utf-8'))
    one = (1, 1, 1, 1)
    noises(settings, (('today, haze rule on', HAZE, one, False), ('the tests forced open', HAZE, one, True), ('the noise figure of line h', HAZE, LINE_H, False), ('both', HAZE, LINE_H, True),
                      ('haze rule off', {}, one, False), ('four times the noise', HAZE, (4, 4, 4, 4), False)))


if __name__ == '__main__':
    main(*sys.argv[1:])
