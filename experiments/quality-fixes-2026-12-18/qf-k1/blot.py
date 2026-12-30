"""The pink blot at row 1: what makes it in arm 2, and which of four settings takes it away. Lines: pass-lines-blot.md. For this photograph only.

    python -B blot.py cause       line 2. No fold
    python -B blot.py settings    line 3. Needs arm-<name>.npz and free-<name>.npy of b, c, d and e from arms.py"""
import sys

import floor as F                                                               # first: the guard of memory, the scratch folders and the look for a flag
import json

import cv2
import numpy as np

import halos as H

AT, SIDE, OUT = F.AT, F.SIDE, F.MINE / 'p3'
SPOTS = {'row 1': (5274, 3954, 25), 'the second spot': (3981, 3614, 12)}
SAME, TENTH, R = .001, .1, 130                                                   # DN; a hue; half a square: row 1 lies 134 px from the edge of the part
SETTINGS = {'b, ratio 1': 'b-from-2', 'c, ratio 4': 'c-from-2', 'd, no ensemble': 'd-from-2', 'e, white floor': 'e-from-2'}
blur = lambda v, s: cv2.GaussianBlur(np.ascontiguousarray(v, np.float32), (0, 0), s)
H.FREE.update({n: OUT / f'free-{f}.npy' for n, f in SETTINGS.items()})


def pinks(n, x, y, r):
    v = H.cut(n, x, y, R)
    return ((v[..., 0] + v[..., 2]) / 2 - v[..., 1] > 50) & (H.far(R) <= r)


def hue(v):
    v = np.maximum(blur(v, 2.), 0) + 2
    return np.log(v[..., 1] / ((v[..., 0] + v[..., 2]) / 2))


def cause():
    sys.path.insert(0, str(F.pathlib.Path(__file__).resolve().parent))
    from called import by_size
    w, first = F.opened(), np.load(F.DEPTH, mmap_mode='r')
    low, high, pair = (np.load(f, mmap_mode='r') for f in (F.OUT / 'low.npy', F.OUT / 'high.npy', OUT / 'pair.npy'))
    arms = {}
    for n, f in (('1', F.FOLDS / 'arm-1.npz'), ('2', OUT / 'arm-M.npz')):
        with np.load(f) as z:
            arms[n] = z['light']
            if n == '2':
                mask = z['mask']
    print('the mask is of', mask.shape)
    for spot, (x, y, r) in SPOTS.items():
        a, b = x - AT[0], y - AT[1]
        s = np.s_[b - R:b + R, a - R:a + R]
        piece = pinks('arm 2', x, y, r)
        lo, hi, two = (np.asarray(v[s], np.float32) for v in (low, high, pair))
        it, one, m = arms['2'][s], arms['1'][s], mask[s]
        away = cv2.distanceTransform(1 - np.uint8(piece), cv2.DIST_L2, 5)
        ring = (away >= 6) & (away <= 14)
        lit = blur(two, 2.)[..., 1] >= 4
        lot, discs, size = np.random.default_rng(317), [], float(np.sqrt(piece.sum() / np.pi))
        i, j = np.nonzero((H.far(R) <= 100) & (away >= 14 + size) & lit)
        ii, jj = np.mgrid[:2 * R, :2 * R]
        for q in lot.permutation(len(i))[:10]:
            discs.append(np.hypot(ii - i[q], jj - j[q]) <= size)
        at = lambda v: (np.abs(v - lo) <= SAME, np.abs(v - hi) <= SAME)
        least, most = at(it)
        h, own, floor_ = hue(it), hue(two), hue(lo)
        tint = h < own - TENTH
        share = lambda q, on: float(q[on].mean()) if on.any() else 0.
        asked = {'B': lambda on, l, t: share(l[..., 1] | t[..., 1], on) >= .8,
                 'B2': lambda on, l, t: share(l[..., 1], on) >= .8 and min(share(l[..., 0], on), share(l[..., 2], on)) <= .2,
                 'B3': lambda on, l, t: min(share(l[..., c], on) for c in range(3)) >= .8 and abs(float(np.median(floor_[on]) - np.median(h[on]))) <= TENTH,
                 'D': lambda on, l, t: share(~(l | t).any(-1) & tint, on) >= .6}
        print(f'\n{spot} {x},{y}: the piece has {int(piece.sum())} px; in it, by red, green, blue: at the least', [round(share(least[..., c], piece), 2) for c in range(3)], 'at the greatest', [round(share(most[..., c], piece), 2) for c in range(3)],
              '; no colour at an end', round(share(~(least | most).any(-1), piece), 2), '; the tint is there', round(share(tint, piece), 2))
        print('   in the ring: at the least', [round(share(least[..., c], ring), 2) for c in range(3)], 'at the greatest', [round(share(most[..., c], ring), 2) for c in range(3)])
        l1, t1 = at(one)
        for k, f in asked.items():
            holds, where = f(piece, least, most), sum(f(d, least, most) for d in discs)
            ringed = f(ring, least, most) if k != 'B' else share(least[..., 1] | most[..., 1], ring) >= .4
            before = f(piece, l1, t1) if k == 'B2' else False
            print(f'   {k}: holds', holds, '; in the ring', ringed, '; at discs by lot', where, 'of', len(discs), *(['; in arm 1', before] if k == 'B2' else []), '->', 'BORNE OUT' if holds and not ringed and where < 3 and not before else 'fails')
        rim = piece & (cv2.erode(np.uint8(piece), np.ones((3, 3), np.uint8)) == 0)

        def border(v):
            on = (v >= .1) & (v <= .9)
            u, near = share(on, rim), share(on, lit & (H.far(R) <= 60))
            return u >= .5 and u >= 2 * near, round(u, 2), round(near, 2)
        got, moved = border(m), [border(np.roll(m, d, ax)) for d in (16, -16) for ax in (0, 1)]
        print('   A: holds, share of the edge px, of the lit px near', got, '; the mask moved', moved, '->', 'BORNE OUT' if got[0] and not any(q[0] for q in moved) else 'fails', '; the mask in the piece at 10, 50, 90 in 100', np.percentile(m[piece], (10, 50, 90)).round(2).tolist())
        mid = lambda v: np.median(v[piece], 0).round(1).tolist()
        print('   light in the piece, DN, red green blue: arm 1', mid(one), 'arm 2', mid(it), 'the pair', mid(two), 'the least', mid(lo), 'the greatest', mid(hi), '; hue: arm 1', round(float(np.median(hue(one)[piece])), 2), 'arm 2', round(float(np.median(h[piece])), 2), 'the pair', round(float(np.median(own[piece])), 2), 'the least', round(float(np.median(floor_[piece])), 2))
        held = np.full((3, int(piece.sum())), -1)
        for k in range(F.N):
            v = np.asarray(w.planes[k][s], np.float32)[piece]
            for c in range(3):
                held[c][(v[:, c] <= lo[piece][:, c] + SAME) & (held[c] < 0)] = k
        print('   the first of the sharp pair', dict(zip(*(q.tolist() for q in np.unique(np.asarray(first[s])[piece], return_counts=True)))))
        for c, word in enumerate(('red', 'green', 'blue')):
            k, many = np.unique(held[c], return_counts=True)
            o = np.argsort(-many)[:6]
            print('   the least of', word, 'is held by plane', {int(k[q]): int(many[q]) for q in o})
        side = np.s_[b - 256:b + 256, a - 256:a + 256] if min(a, b) >= 256 and max(a, b) <= SIDE - 256 else None
        if side is None:
            a0, b0 = min(max(a - 256, 0), SIDE - 512), min(max(b - 256, 0), SIDE - 512)
            side = np.s_[b0:b0 + 512, a0:a0 + 512]
        part = np.zeros((SIDE, SIDE), bool)
        part[s] = piece
        on = part[side][::2, ::2]
        for n in ('1', '2'):
            d = by_size(arms[n][side] - np.asarray(pair[side]))
            print(f'   arm {n} less the pair by size (px 2, 4, 8 .. and all that is broader), red green blue', [np.mean(q[on], 0).round(1).tolist() for q in d])


def green(n, shots):
    x, y, r = SPOTS['row 1']
    v = H.cut(n, x, y, R)
    return int(((v[..., 1] - (v[..., 0] + v[..., 2]) / 2 >= shots + 30) & (H.far(R) <= r)).sum())


def settings():
    import arms as A
    P, x = A.P, SPOTS['row 1']
    over = lambda n: (lambda v: v[..., 1] - (v[..., 0] + v[..., 2]) / 2)(H.cut(n, *x[:2], R))
    shots = np.maximum(over('shot 1'), over('shot 2'))
    names = ('shot 1', 'shot 2', 'chosen', 'second', 'arm 1', 'arm 4', 'arm 2', 'arm 3', *SETTINGS)
    p = {n: [int(pinks(n, *q).sum()) for q in SPOTS.values()] for n in names}
    g = {n: green(n, shots) for n in names}
    for n in names:
        print(n.ljust(16), 'pink at row 1 and at the second spot', p[n], '; grey-green at row 1', g[n])
    gone = lambda n: (p[n][0] <= 5, p[n][1] <= 2)
    voice = g['arm 1'] >= 40 and g['arm 1'] >= 5 * max(g['arm 2'], 1)
    print('CONTROLS: arms 2 and 3 fail', [gone(n) for n in ('arm 2', 'arm 3')], '; the second shot passes', gone('shot 2'), '; the grey-green count has a voice', voice)
    q = P.Asked()
    said = lambda n: q(np.asarray(H.source(n)[0][:] if n not in H.FILES else H.source(n)[0][AT[1]:AT[1] + SIDE, AT[0]:AT[0] + SIDE, :3], np.float32) / 257)
    bad, one = said('chosen')['bad'], said('arm 1')
    right = json.loads((P.D1 / 'before.json').read_text('utf-8'))['controls right']
    want = {**{n: P.FIVE[n] for n in ('haze', 'stump', 'strip', 'sliver', '(i)') if n in P.FIVE}, '4801,3186': (4801, 3186)}
    lots = {f'{a},{b}': (a, b) for a, b in (F.PLACES[n] for n in F.BY_LOT) if (a, b) != (4801, 3186)}
    print('controls of the five places as they were', right)
    start = None
    for n in ('arm 2', *SETTINGS):
        its, came, less = said(n), {}, {}
        for k, z in want.items():
            at = P.disc(*z)
            came[k], how = P.back(one, its, at, at & bad)
            came[k] = came[k], how['share'], how['kept']
        for k, z in lots.items():
            at = P.disc(*z)
            less[k] = P.back(one, its, at, at & bad)[1]['share'][1]
        start = start or less
        worse = {k: round(v - start[k], 3) for k, v in less.items() if v > start[k] + .02}
        kept = all(v[0] is True for v in came.values()) and not worse
        print(f'\n{n}: comes back (yes, share of px lost in arm 1 and here, kept)', came, '\n   by lot, share lost', less, '; over .02 more than arm 2', worse, '\n   the gain is', 'KEPT' if kept else 'NOT KEPT')
        if n != 'arm 2':
            both, half = gone(n), (p[n][0] <= p['arm 2'][0] / 2, p[n][1] <= p['arm 2'][1] / 2)
            back_ = g[n] > g['arm 1'] / 4 if voice else None
            print('   the two spots gone', both, '; the grey-green blot is back', back_, '->', 'TAKES THE BLOT AWAY IN THE FOLD, BY THE PINK COUNT' + (', AND KEEPS THE GAIN' if kept else ', BUT NOT THE GAIN') if all(both) and back_ is False else
                  'traded for the grey-green blot' if all(both) and back_ else 'in part' if any(both) or all(half) else 'does not')


if __name__ == '__main__':
    {'cause': cause, 'settings': settings}[sys.argv[1]]()
