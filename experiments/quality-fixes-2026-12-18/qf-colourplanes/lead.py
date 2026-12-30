"""Two questions to the saved counts, both set by the reader (reviews/lines-read.md, fourth section). No merge is folded and nothing is planted.

Run: python -B lead.py step0 <file of count.py>=<its merge, in words> [...]     B and D: what faint green loses, in place or stray, and how much of it could be seen
     python -B lead.py loss <file>=<its merge> [...]                              A 1: red lost where green in the same cell is kept, blue too, and turned round
     python -B lead.py seen <folder of its window> <outline.png> <file>=<its merge> [...]  the second limit set anew: what is lost in the picture that was chosen
     python -B lead.py sheet <file> <folder of its window> <out>                  12 strays and 12 in place by lot, as <out>-stray.png and <out>-in-place.png
Every limit is the reader's. `sheet` opens a window and reads it only; `seen` reads where one lies."""
import pathlib
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'scripts')]

FAINT, STRONG = ((4, 8), (8, 16)), 16
WIDER, FEWEST = 2, 3                            # planes on each side; neighbours, or it has none
SEEN, ENOUGH, KEPT = .33, .01, .75              # in 100 of the light; of the window's cells; of green in place at 4 to 8: the reader's limits
BAND, DARK, SLOPE = .118, 1.78, .404            # a shot's noise in the band, and its noise
SEED, MANY = 29, 12
PLACES = 'in place', 'stray', 'no neighbour'


def whole(file):
    with np.load(file) as z:
        return {k: z[k] for k in ('best', 'have', 'up', 'sharp', 'why', 'animal')}


def lie(sharp, strong, of=None):
    """Of each cell 0, 1 or 2 as PLACES: does its sharp shot lie among those of the eight round it that have strong green?"""
    h, w = sharp.shape
    s, ok = np.pad((sharp if of is None else of).astype(int), 1), np.pad(strong, 1)              # `of`: the sharp shots of the neighbours, if of another colour
    ways = [(a, b) for a in (0, 1, 2) for b in (0, 1, 2) if (a, b) != (1, 1)]
    its = np.stack([s[a:a + h, b:b + w] for a, b in ways])
    good = np.stack([ok[a:a + h, b:b + w] for a, b in ways])
    low, high = np.where(good, its, 10 ** 6).min(0) - WIDER, np.where(good, its, -10 ** 6).max(0) + WIDER
    return np.where(good.sum(0) < FEWEST, 2, np.where((sharp >= low) & (sharp <= high), 0, 1))


def faint(file):
    """(the saved arrays of green, kept, 0 to 2 as PLACES, the contrast that is lost in 100, the light)."""
    a = whole(file)
    best, have, up, sharp, why = (a[k][..., 1] for k in ('best', 'have', 'up', 'sharp', 'why'))
    asked, kept = why == 0, up / have
    with np.load(pathlib.Path(file).with_suffix('.drawing.npz')) as z:
        light = np.take_along_axis(z['light'][..., 1], sharp[None].astype(int), 0)[0].astype(float)
    light = np.maximum(light, 1)
    lost = 100 * (1 - kept) * np.sqrt(np.maximum(best, 0)) * BAND * np.sqrt(DARK + SLOPE * light) / light
    return dict(animal=str(a['animal']), best=best, have=have, up=up, sharp=sharp, asked=asked, kept=kept, inside=why != 2, place=lie(sharp, asked & (best >= STRONG)), lost=lost, light=light)


def step0(pairs):
    for file, merge in pairs:
        a = faint(file)
        cells = int(a['inside'].sum())
        print(f'\n{pathlib.Path(file).stem}, merge: {merge}; {cells} cells')
        share = lambda here: a['up'][here].sum() / a['have'][here].sum() if here.any() else np.nan
        lot = np.random.default_rng(SEED)
        mixed = a['sharp'].copy()
        mixed[a['asked']] = lot.permutation(mixed[a['asked']])                  # the sharp shots by lot among the cells: what "in place" says of nothing
        by_lot = lie(mixed, a['asked'] & (a['best'] >= STRONG))
        first = np.nan
        for low, high in FAINT:
            here = a['asked'] & (a['best'] >= low) & (a['best'] < high)
            k = a['kept'][here]
            print(f'   green at {low} to {high}: {here.sum()} cells, kept {share(here):.3f}, median {np.median(k):.3f}; under .2: {(k < .2).sum()}, between: {((k >= .2) & (k <= .8)).sum()}, over .8: {(k > .8).sum()}')
            print('      by tenths from under 0 to over 1:', np.histogram(np.clip(k, -.05, 1.05), np.arange(-1, 12) / 10)[0].tolist())
            for q, name in enumerate(PLACES):
                its = here & (a['place'] == q)
                if its.any():
                    print(f'      {name:13} {its.sum():6} cells, kept {share(its):.3f}, median {np.median(a["kept"][its]):.3f}; light {np.median(a["light"][its]):.0f}; lose {SEEN} in 100 or more: {(its & (a["lost"] >= SEEN)).sum()}')
            print(f'      by lot, of {here.sum()}: in place {(here & (by_lot == 0)).sum()}, stray {(here & (by_lot == 1)).sum()}')
            if low == 4:
                first = share(here & (a['place'] == 0))
        its = a['asked'] & (a['best'] < STRONG) & (a['place'] == 0) & (a['lost'] >= SEEN)
        dark = its & (a['light'] < 100)
        seen = its.sum() / cells
        ends = [w for w, no in ((f'in place it keeps {first:.3f}, {KEPT} or more', first >= KEPT), (f'{seen:.2%} of the cells lose what an eye sees, under 1 in 100', seen < ENOUGH)) if no]
        print(f'   THE TWO NUMBERS: kept in place at 4 to 8: {first:.3f}; cells in place under 16 that lose {SEEN} in 100 or more: {its.sum()}, {seen:.2%} of the cells ({dark.sum()} of them on light under 100)')
        print('   ' + ('THE LEAD ENDS here: ' + '; '.join(ends) if ends else 'the lead goes on: neither limit is reached'))
        every = a['asked'] & (a['best'] >= STRONG) & (a['lost'] >= SEEN)
        print(f'   beside it, no limit: strong green, 16 and more, that loses as much: {every.sum()} cells, {every.sum() / cells:.2%}')


# the reader's second limit, set anew AFTER step 0's first numbers were seen: what a cell loses in the picture that was chosen for this beetle, SHOWPIECE_DEEP of
# experiments/agent-develop-2026-12-24/sternocera/code/hand.py, both curves as they stand there
LEVEL = [(0, -.6), (3, 1.8), (5, 3.7), (7, 5.45), (9, 7.0), (11, 8.55), (14, 10.55), (18, 12.5)]
TONE = [(1.5, 0), (2.6, 1.), (3.8, 5), (5.2, 17), (6.7, 38), (8.2, 58), (9.8, 75), (11.4, 86), (13, 92.5), (15, 97), (19, 99.5)]
RELIEF, ABOVE, DIM, SEEN_L = 1.25, 1.57, 100, .33               # the look's most on relief; eps 3 less the haze it takes off; steps; L*, root mean square
FULL, PEDESTAL, LEAST, STOPS = 14848, .000292, .000252, 4.5     # the plain develop of the same day: its ground key, and its exposure


def curve(points, slope=0):
    from scipy.interpolate import PchipInterpolator             # as grade.py lays its curves
    x, y = zip(*points)
    f = PchipInterpolator(x, y).derivative(slope) if slope else PchipInterpolator(x, y)
    return lambda v: np.where((v < x[0]) | (v > x[-1]), 0, f(np.clip(v, x[0], x[-1]))) if slope else f(np.clip(v, x[0], x[-1]))


def chosen(light, gone):
    """L* that is lost in the chosen picture. `gone`: what is lost, in sensor steps, root mean square."""
    stops = gone / ((light + ABOVE) * np.log(2))
    return RELIEF * stops * curve(TONE, 1)(curve(LEVEL)(np.log2(light + ABOVE)))


def plain(light, gone):
    """The same through the plain develop, without the look's relief: ground key, 4.5 stops, L* of what comes out."""
    key = np.maximum(light / FULL - PEDESTAL, 1e-9)
    t = np.clip(np.log2(key / LEAST), 0, 1)                     # Backdrop::membership: smooth over the one stop above its level
    left = t * t * (3 - 2 * t)
    y = np.minimum(light / FULL * left * 2 ** STOPS, 1)
    slope = np.where(y > (6 / 29) ** 3, 116 / 3 * np.cbrt(np.maximum(y, 1e-9)), 903.3 * y)      # of L* by the natural logarithm of light
    return slope * gone / light


def outline(w, file):
    """[i, j] of the window's cells: do they lie inside the outline that was drawn for the chosen picture?"""
    import cv2
    from bench import _upright
    m = cv2.imread(file, 0)
    wide, high = w._size[::-1] if w.turn % 2 else w._size
    m = cv2.resize(np.float32(m > 127), (wide // 16, high // 16), interpolation=cv2.INTER_AREA) > .5
    x, y, a, b = _upright(w._rect, w._size, w.turn)
    assert x % 16 == y % 16 == 0
    return m[y // 16:(y + b) // 16, x // 16:(x + a) // 16]


def seen(folder, mask, pairs):
    from bench import Window
    skin = outline(Window(folder).wide, mask)
    for file, merge in pairs:
        a = faint(file)
        cells, light = int(a['inside'].sum()), a['light']
        gone = (1 - a['kept']) * np.sqrt(np.maximum(a['best'], 0)) * BAND * np.sqrt(DARK + SLOPE * light)
        looks = {'the chosen picture': chosen(light, gone), 'plain develop, +4.5': plain(light, gone), 'plain, and 1.25 of relief': RELIEF * plain(light, gone)}
        print(f'\n{pathlib.Path(file).stem}, merge: {merge}; {cells} cells, {int((skin[:light.shape[0], :light.shape[1]] & a["inside"]).sum())} of them inside the outline')
        base = a['asked'] & (a['place'] == 0)
        for name, here in (('faint green, 4 to 16', base & (a['best'] < STRONG)), ('strong green, 16 and more', base & (a['best'] >= STRONG))):
            print(f'   {name}: {here.sum()} cells in place, {(here & (light < DIM)).sum()} under {DIM} steps; inside the outline {(here & skin).sum()}, of those under {DIM} steps {(here & skin & (light < DIM)).sum()} of {(here & (light < DIM)).sum()}')
            for look, l in looks.items():
                dim, lit = here & (light < DIM) & (l >= SEEN_L), here & (light >= DIM) & (a['lost'] >= SEEN)
                print(f'      {look:26} {dim.sum() + lit.sum():6} cells, {(dim | lit).sum() / cells:7.2%}: {dim.sum()} under {DIM} steps by {SEEN_L} L*, {lit.sum()} above by the old limit; by L* at every light {(here & (l >= SEEN_L)).sum()}, {(here & (l >= SEEN_L)).sum() / cells:.2%};'
                      f' loss in L*, median and 99th in 100: {np.median(l[here]):.3f}, {np.percentile(l[here], 99):.3f}')
    for light in (12., 33., 100.):                              # the reader's own table, by hand: .09 .09 .16, .15 .14 .26, .18 .17 .30; and .4 at 12 steps in the plain one
        line = [(t, k, np.sqrt(t) * (1 - k) * BAND * np.sqrt(DARK + SLOPE * light)) for t, k in ((6, .53), (12, .68), (16, .5))]
        print(f'   a cell of {light:.0f} steps at t 6, 12, 16: chosen', [round(float(chosen(np.array(light), g)), 3) for *_, g in line], 'plain', [round(float(plain(np.array(light), g)), 3) for *_, g in line])


FOUND, TWICE = .01, 2                                           # of the cells with both asked and in place; times the share turned round


def loss(pairs):
    """Red or blue lost where green in the same cell is kept. A cell counts only where the lost colour's own sharp shot is in place; turned round, green's own."""
    from measure import GREEN, LAYERS, OF
    by, bins = {}, ((4, 8), (8, 16), (16, np.inf))
    for file, merge in pairs:
        a = whole(file)
        stem = pathlib.Path(file).name.split('.')[0]
        with np.load(pathlib.Path(file).with_name(stem + '.drawing.npz')) as z:
            all_light = z['light']
        kept, asked, layers = a['up'] / a['have'], a['why'] == 0, a['best'].shape[-1]
        shape = a['best'].shape[:2]
        times = 1 if shape == all_light.shape[1:3] else 2       # with cells of 8 px the light is that of the 16 px round them
        i, j = (np.minimum(np.arange(n) // times, m - 1) for n, m in zip(shape, all_light.shape[1:3]))
        print(f'\n{pathlib.Path(file).stem}, merge: {merge}; {int((a["why"][..., 1] != 2).sum())} cells')
        for c in (q for q in (0, 2, 4) if q < layers):
            g = GREEN[c]
            strong = asked[..., g] & (a['best'][..., g] >= STRONG)
            its, green = (lie(a['sharp'][..., v], strong, a['sharp'][..., g]) for v in (c, g))
            light = all_light[a['sharp'][..., c].astype(int), i[:, None], j[None], OF[c]].astype(float)
            both = asked[..., c] & asked[..., g]
            one, turned = both & (kept[..., c] < .5) & (kept[..., g] >= .8), both & (kept[..., g] < .5) & (kept[..., c] >= .8)
            print(f'   {LAYERS[c]:24} both asked in {both.sum()} cells; its own shot in place {(both & (its == 0)).sum()}, stray {(both & (its == 1)).sum()}, no neighbour {(both & (its == 2)).sum()}; lost beside kept green, in place: {(one & (its == 0)).sum()}, stray: {(one & (its == 1)).sum()}')
            for low, high in bins:
                b, d = both & (a['best'][..., c] >= low) & (a['best'][..., c] < high), both & (a['best'][..., g] >= low) & (a['best'][..., g] < high)
                m, n = b & (its == 0), d & (green == 0)
                print(f'      t {low} to {high}: {(one & m).sum()} of {m.sum()}, {(one & m).sum() / max(m.sum(), 1):.2%}, under {DIM} steps {(one & m & (light < DIM)).sum()} of {(m & (light < DIM)).sum()}; turned round {(turned & n).sum()} of {n.sum()}, {(turned & n).sum() / max(n.sum(), 1):.2%}' + ('; no verdict hangs on it' if low == 4 else ''))
            m, n = both & (its == 0) & (a['best'][..., c] >= 8), both & (green == 0) & (a['best'][..., g] >= 8)
            by.setdefault((str(a['animal']), LAYERS[c]), []).append([(one & m).sum(), m.sum(), (turned & n).sum(), n.sum()])
    print('\nTHE VERDICT, t of 8 and more, in place: 1 in 100 or more, and twice the share turned round')
    good = {}
    for (animal, name), v in by.items():
        x, m, y, n = np.sum(v, 0)
        p, q = x / max(m, 1), y / max(n, 1)
        good[animal, name] = bool(p >= FOUND and p >= TWICE * q)
        print(f'   {animal:14} {name:24} {x} of {m}, {p:.2%}; turned round {y} of {n}, {q:.2%}: {"FOUND" if good[animal, name] else "not found"}')
    for name in dict.fromkeys(k[1] for k in good):
        its = [a for (a, b), v in good.items() if b == name and v and '-' not in a]
        print(f'   {name}: found on {its}:', 'SAID of the animals' if len(its) >= 2 else 'not said')


def sheet(file, folder, out):
    import cv2
    from bench import Window
    from measure import CELL
    side, zoom, white = 64, 3, np.float32([1.78, 1, 2.57])
    a, w, lot = faint(file), Window(folder).wide, np.random.default_rng(SEED)
    merge = w.whole
    here = a['asked'] & (a['best'] >= 4) & (a['best'] < 8)

    def show(v, low, high):
        v = np.uint8(np.rint(255 * np.clip((v - low) / max(high - low, 1e-6), 0, 1) ** (1 / 2.2)))
        v = v if v.ndim == 3 else np.repeat(v[..., None], 3, 2)
        return np.pad(np.repeat(np.repeat(v, zoom, 0), zoom, 1), ((0, 8), (0, 8), (0, 0)), constant_values=40)

    for q, name in ((1, 'stray'), (0, 'in-place')):
        its = np.argwhere(here & (a['place'] == q))
        rows = []
        for n, (i, j) in enumerate(its[lot.permutation(len(its))[:MANY]]):
            k = int(a['sharp'][i, j])
            y, x = (int(np.clip(v * CELL + CELL // 2 - side // 2, 0, s - side)) for v, s in zip((i, j), merge.shape))
            two = np.stack([np.float32(v[y:y + side, x:x + side]) for v in (merge, np.asarray(w.planes[k]))])
            top, (low, high) = np.percentile(two * white, 99.5), np.percentile(two[..., 1], (.5, 99.5))
            rows.append(np.hstack([show(two[0] * white, 0, top), show(two[1] * white, 0, top), show(two[0][..., 1], low, high), show(two[1][..., 1], low, high)]))
            print(f'{name} {n + 1}: at {x}, {y}, plane {k}, t {a["best"][i, j]:.1f}, kept {a["kept"][i, j]:.2f}, light {a["light"][i, j]:.0f}, contrast lost {a["lost"][i, j]:.2f} in 100')
        if rows:
            half = (len(rows) + 1) // 2                                         # two columns; the second begins at row 7
            rows += [np.zeros_like(rows[0])] * (2 * half - len(rows))
            cv2.imwrite(f'{out}-{name}.png', np.hstack([np.vstack(rows[:half]), np.vstack(rows[half:])])[..., ::-1])


if __name__ == '__main__':
    if sys.argv[1] == 'seen':
        seen(*sys.argv[2:4], [p.split('=', 1) for p in sys.argv[4:]])
    elif sys.argv[1] == 'sheet':
        sheet(*sys.argv[2:])
    else:
        {'step0': step0, 'loss': loss}[sys.argv[1]]([p.split('=', 1) for p in sys.argv[2:]])
