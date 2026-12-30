"""Part 2: is the second read called in where a place stays dark, what keeps it out, and which sizes lack the light? Lines: pass-lines-2.md.

    python -B called.py darkest   the noise of the darkest and the brightest plane of each cell, over the model's. Reads the planes; no fold
    python -B called.py count     both lines. Needs `arms.py fold M`, and part 1's fold without the clamp"""
import sys

import floor as F                                                               # first: the guard of memory, the scratch folders and the look for a flag
import cv2
import numpy as np

OUT = F.MINE / 'p2'
STAY = {n: F.PLACES[n] for n in ('(ii)', 'lost', 'lot 3430,3051')}
BACK = {n: F.PLACES[n] for n in ('haze', 'strip', 'sliver', '(i)', 'lot 4801,3186')}
DARK, GAIN = F.MODEL[0]                                                         # of one sample, all colours
RANGE, FAILS, OFF, MANY = (6., 12.), (8., 16.), .02, 60
EDGE = 12                                                                       # cells at the edge of the part, where the growing and smoothing wants what lies outside
FINE = 4                                                                        # the sizes that the second read makes anew: 2, 4, 8 and 16 px
cells = lambda a: a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, *a.shape[2:]).swapaxes(1, 2).reshape(a.shape[0] // 2, a.shape[1] // 2, 4, *a.shape[2:])
big = lambda a: a.repeat(2, 0).repeat(2, 1)


def darkest():
    import bench
    w = F.opened()
    least = most = low = high = None
    for k in range(F.N):
        data = w._read(k)
        luma, v = .5 * (data[1] + data[2]), data[-1]
        times = v / (.5 * (DARK + GAIN * np.maximum(luma, 0)))
        if k == 0:
            least, most, low, high = luma.copy(), luma.copy(), times.copy(), times.copy()
            continue
        a, b = luma < least, luma > most
        least[a], low[a], most[b], high[b] = luma[a], times[a], luma[b], times[b]
    np.savez(OUT / 'times.npz', **{n: np.array(w._stand(bench._spread(v)))[::2, ::2] for n, v in (('low', low), ('high', high))})
    print('kept; the darkest plane has the model\'s own noise, to one in a hundred, at', round(float((np.abs(low - 1) < .01).mean()), 3), 'of the cells; at 10 50 90 in 100', np.percentile(low, (10, 50, 90)).round(2).tolist())


def mask(out, band):
    """The second read's mask from the range alone: a ramp, the greatest within 4 cells, smoothed twice."""
    from bench.replay import _smooth
    m = np.clip((out - band[0]) / (band[1] - band[0]), 0, 1).astype(np.float32)
    return _smooth(_smooth(cv2.dilate(m, np.ones((9, 9), np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0)))


def by_size(d):
    """A difference of light, [i, j, colour] in px, parted by size: [size, cells, colour]. The last is all that is broader."""
    from bench.replay import differences, expand, gaussian
    out = []
    for c in range(3):
        g = gaussian(cells(d[..., c]).mean(2).astype(np.float32), 7)
        lv = differences(g)
        for k in range(len(lv)):
            for q in range(k, 0, -1):
                lv[k] = expand(lv[k], g[q - 1].shape)
        out.append(np.stack(lv))
    return np.stack(out, -1)


def count():
    import places as P
    low, high = np.load(F.OUT / 'low.npy'), np.load(F.OUT / 'high.npy', mmap_mode='r')
    total = np.load(F.OUT / 'sum-1.npz')['light']
    with np.load(F.MINE / 'p3/arm-M.npz') as z:
        two, m = z['light'], z['mask'][::2, ::2]
    one = np.load(F.FOLDS / 'arm-1.npz')['light']
    print('fold M against the kept arm 2: values that differ', int((two != np.load(F.FOLDS / 'arm-2.npz')['light']).sum()))
    t = np.load(OUT / 'times.npz')
    spread = lambda v, times: np.sqrt((DARK + GAIN * np.maximum(v, 0)) * big(times)[..., None])
    under = (low - total) / spread(low, t['low'])
    out = np.maximum(cells(under), cells((total - high) / spread(high, t['high']))).max((2, 3))
    alone = mask(out, RANGE)
    inner = np.zeros(m.shape, bool)
    inner[EDGE:-EDGE, EDGE:-EDGE] = True
    for word, a in (('6 to 12', alone), ('8 to 16', mask(out, FAILS))):
        print(f'MY ARITHMETIC, {word}: the engine\'s mask over the one from the range alone, most', round(float((m - a)[inner].max()), 4), '; cells over by .02', int((m - a > OFF)[inner].sum()), 'of', int(inner.sum()))
    same = lambda v: np.abs(v[..., 1] - low[..., 1]) <= F.SAME
    left, lifted = same(one) & same(two), same(one) & (two[..., 1] - low[..., 1] >= 1)
    strong, px = P.Asked().strong, big(m)
    print('mask under .1 over the part', round(float((m[inner] < .1).mean()), 3), 'over .5', round(float((m[inner] > .5).mean()), 3), '| of the px with drawing', round(float((px < .1)[strong].mean()), 3), round(float((px > .5)[strong].mean()), 3))
    i, j = np.mgrid[:F.SIDE, :F.SIDE]
    half, moved = np.rot90(px, 2), np.roll(px, 64, 1)
    met, wrong, ranged = {}, [], {}
    for n, (x, y) in (STAY | BACK).items():
        on = np.hypot(i - (y - F.AT[1]), j - (x - F.AT[0])) <= F.DISC
        print(f'\n{n} {x},{y}', '(stays dark)' if n in STAY else '(comes back)')
        for word, cut in (('with drawing', strong), ('all px', np.ones_like(strong))):
            a, b = left & on & cut, lifted & on & cut
            say = lambda v, s: round(float(s(v).mean()), 3) if v.size else None
            print(f'   {word}: left {int(a.sum())} px, mask under .1 on', say(px[a], lambda v: v < .1), 'over .9 on', say(px[a], lambda v: v > .9), '; turned half round', say(half[a], lambda v: v < .1), 'moved', say(moved[a], lambda v: v < .1), '| lifted', int(b.sum()), 'px, over .5 on', say(px[b], lambda v: v > .5))
            if word == 'with drawing' and n in STAY:
                enough = a.sum() >= MANY
                met[n] = None if not enough else bool((px[a] < .1).mean() >= .8)
                wrong += [n] if enough and max((half[a] < .1).mean(), (moved[a] < .1).mean()) >= .8 else []
                shut = a & (px < .1)
                ranged[n] = round(float((big(alone)[shut] < .1).mean()), 3) if shut.sum() else None
                print('   of the left px with a mask under .1, the range alone keeps out', ranged[n])
        mid = np.hypot(i - (y - F.AT[1]), j - (x - F.AT[0])) <= F.MID
        print('   in the middle, the mask', round(float(np.median(px[mid])), 3), 'from the range alone', round(float(np.median(big(alone)[mid])), 3), '| the sum under the least, DN', F.said(np.median((low - total)[mid], 0), 1), 'spreads', F.said(np.median(under[mid], 0), 1))
        pair = np.load(F.MINE / 'p3/pair.npy', mmap_mode='r')
        for word, v in (('the sum before the clamp', total), ('arm 1', one), ('arm 2', two)):
            r = 512
            s = np.s_[max(y - F.AT[1] - r, 0) // 128 * 128:min(y - F.AT[1] + r, F.SIDE) // 2 * 2, max(x - F.AT[0] - r, 0) // 128 * 128:min(x - F.AT[0] + r, F.SIDE) // 2 * 2]
            parts = by_size(np.asarray(pair[s], np.float32) - v[s])[:, mid[s][::2, ::2]].mean(1)
            whole = parts.sum(0)
            print(f'   {word} lacks, DN', F.said(whole, 1), '; of it in 2 to 16 px', F.said(parts[:FINE].sum(0) / whole), 'and over', F.said(parts[FINE:].sum(0) / whole), '| green by size, from 2 px on', F.said(parts[:, 1], 1))
    print('\nLINE 1:', met, 'CANNOT TELL, these pass turned or moved: ' + str(wrong) if wrong else 'cannot tell' if None in met.values() else 'MET' if all(met.values()) else 'MISSED', '\nLINE 2, kept out by the range alone:', ranged)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    sys.path.insert(0, 'G:/strehl-work/qf-k1/tools')
    {'darkest': darkest, 'count': count}[sys.argv[1]]()
