"""Part 3, the second set of measures: does a picture part from the two sharp shots by more than they part from each other? Lines: pass-lines-3b.md. No fold.

    python -B beside.py made      the program on made ground: what it must find and must not
    python -B beside.py shots     the two sharp shots and the next plane, in the merge's light
    python -B beside.py null      the first shot against the pair of the second and the next. If it fails, nothing below is run
    python -B beside.py rows      the four rows in both finished files, the box by chance, the ten by lot, the eight clean ones
    python -B beside.py plants    the plants and what must not be named, in the merge's light and in finished px

It writes into this lane's scratch alone."""
import sys

import floor as F                                                               # first: the guard of memory, the scratch folders and the look for a flag
import cv2
import json
import numpy as np

import faults as Q

AT, SIDE, N, OUT, KEPT = F.AT, F.SIDE, F.N, F.MINE / 'p3', Q.KEPT
TENTH, PX, RIM, WITHIN, CELL, LIT, NULL = .1, 60, .25, 6, 40, 4., 2             # beyond both shots; a piece; so much of its rim changes by a tenth within so many px; the null: so many in 1,000 lit cells
ROUND, GLINT, SOFT, FAR = 60, .3 * 14848, 16, 30
DN, STEPS = 4., 12.                                                             # added before the logarithm
KINDS = 'lighter', 'darker', 'pink', 'greenish'
BOXES = {'1': (14, 20, ('pink',)), '3': (24, 24, ('lighter',)), '5': (16, 60, ('lighter', 'pink')), '6': (70, 60, ('lighter', 'pink'))}
CLEAN = [[5144, 4738], [4908, 4750], [4036, 4039], [3844, 4357], [5208, 4243], [3895, 4626], [4738, 3433], [5056, 3894]]      # clean-places.json of qf-strayplanes
NAMED = [r[:2] for r in Q.ROWS.values()] + [tuple(p) for p in F.PLACES.values()]
blur = Q.blur
eight = np.ones((3, 3), np.uint8)


def two(v, added):
    """The logarithm of green, and of green less that of the mean of red and blue: light blurred by 2 px."""
    v = np.maximum(blur(v, 2.), 0) + added
    green = np.log(v[..., 1])
    return np.stack([green, green - np.log((v[..., 0] + v[..., 2]) / 2)])


class Pair:
    """Two shots and what they allow."""

    def __init__(self, one, other, added, guard):
        self.added, self.guard = added, guard
        self.pair = (one + other) / 2
        self.mid = two(self.pair, added)
        a, b = two(one, added) - self.mid, two(other, added) - self.mid
        self.low, self.high = np.minimum(a, b), np.maximum(a, b)

    def cut(self, s):
        out = Pair.__new__(Pair)
        out.added, out.guard, out.pair = self.added, self.guard[s], self.pair[s]
        out.mid, out.low, out.high = (v[(slice(None), *s)] for v in (self.mid, self.low, self.high))
        return out

    def pieces(self, v):
        """{kind: (numbered px, [the px of each, has it an edge, is half of it guarded])}"""
        d, out = two(v, self.added) - self.mid, {}
        near = np.ones((WITHIN + 1,) * 2, np.uint8)
        moves = [cv2.dilate(q, near) - cv2.erode(q, near) >= TENTH for q in d]
        for k, (what, up) in {'lighter': (0, 1), 'darker': (0, 0), 'pink': (1, 0), 'greenish': (1, 1)}.items():
            on = d[what] > self.high[what] + TENTH if up else d[what] < self.low[what] - TENTH
            n, of, stats, _ = cv2.connectedComponentsWithStats(np.uint8(on), connectivity=8)
            size = stats[:, 4]
            rim = on & (cv2.erode(np.uint8(on), eight) == 0)
            many = np.maximum(np.bincount(of[rim], minlength=n), 1)
            edge = np.bincount(of[rim & moves[what]], minlength=n) >= RIM * many
            shut = np.bincount(of[self.guard & on], minlength=n) * 2 >= size
            ok = size >= PX
            ok[0] = False
            out[k] = np.where(ok[of], of, 0), np.stack([size, edge, shut], 1)
        return out


def edged(found, bar=True):
    """How many pieces with an edge there are of each kind; with `bar` those on guarded px are left out."""
    out = {}
    for k, (m, about) in found.items():
        some = np.unique(m[m > 0])
        out[k] = int((about[some, 1].astype(bool) & ~(about[some, 2].astype(bool) & bar)).sum())
    return out


def close(found, x, y, r=ROUND):
    i, j = np.ogrid[:SIDE, :SIDE]
    on, out = np.hypot(i - y, j - x) <= r, {}
    for k, (m, about) in found.items():
        some = np.unique(m[on])
        some = some[some > 0]
        out[k] = int((about[some, 1].astype(bool) & ~about[some, 2].astype(bool)).sum())
    return out


def asked(found, row, x, y):
    """Is the row found with its box there? And the best piece of its kinds: the share of the box, its kind, its size over the box, has it an edge."""
    w, h, kinds = BOXES[row]
    s, best = np.s_[y - h // 2:y + h // 2, x - w // 2:x + w // 2], []
    for k in kinds:
        m, about = found[k]
        for n in np.unique(m[s]):
            if n:
                share, size, edge = float((m[s] == n).mean()), float(about[n, 0] / (w * h)), bool(about[n, 1])
                best.append((share >= .5 and size <= 4 and edge, round(share, 2), k, round(size, 1), edge))
    return max(best) if best else (False, 0, '', 0, False)


def guard():
    import arms as A
    q = A.P.Asked()
    assert q.ringed is not None
    return np.asarray(q.step | q.ringed, bool)


def lights():
    """[first shot, second shot, next plane] in the merge's light."""
    return np.load(OUT / 'three.npy', mmap_mode='r')


def shots():
    w, d = F.opened(), np.load(KEPT / 'rim-depth.npy').astype(int)
    out = np.zeros((3, SIDE, SIDE, 3), np.float32)
    for k in range(N):
        some = [np.minimum(d + n, N - 1) == k for n in range(3)]
        if any(s.any() for s in some):
            v = np.ascontiguousarray(w.planes[k], np.float32)
            for n, s in enumerate(some):
                out[n][s] = v[s]
    np.save(OUT / 'three.npy', out)
    np.save(OUT / 'guard.npy', guard())
    print('the pair is that of the first set: values that differ by over .01 DN', int((np.abs((out[0] + out[1]) / 2 - np.load(OUT / 'pair.npy')) > .01).sum()), '; guarded px', round(float(np.load(OUT / 'guard.npy').mean()), 3))


def null():
    t, shut = lights(), np.load(OUT / 'guard.npy')
    p = Pair(np.array(t[1]), np.array(t[2]), DN, shut)
    n = SIDE // CELL
    lit = int((np.median(p.pair[..., 1].reshape(n, CELL, n, CELL).swapaxes(1, 2).reshape(n * n, -1), 1) >= LIT).sum())
    found = p.pieces(np.array(t[0]))
    every, free = edged(found, bar=False), edged(found)
    rate = sum(free.values()) / lit * 1000
    print('THE NULL: pieces with an edge', every, '; of them not on guarded px', free, '; lit cells', lit, '; in 1,000 of them', round(rate, 2), ', with the guarded', round(sum(every.values()) / lit * 1000, 2), '; veils', {k: len(np.unique(m)) - 1 - every[k] for k, (m, _) in found.items()})
    (OUT / 'null.json').write_text(json.dumps({'passes': rate <= NULL}), 'utf-8')
    print('THE NULL', 'PASSES' if rate <= NULL else 'FAILS: there is no measure, and nothing below is run')


def stands():
    if not json.loads((OUT / 'null.json').read_text('utf-8'))['passes']:
        sys.exit('the null failed: nothing below is run')


def shot(n):
    return np.asarray(np.load(KEPT / f'rim-shot-{n}.npy', mmap_mode='r'), np.float32) / 257


def ground():
    """arm 1's light, its glints, and how far each px is from one"""
    with np.load(F.FOLDS / 'arm-1.npz') as z:
        light = z['light']
    glint = light.max(-1) > GLINT
    return light, glint, cv2.distanceTransform(1 - np.uint8(glint), cv2.DIST_L2, 5)


def rows():
    stands()
    p, away = Pair(shot('one'), shot('two'), STEPS, np.load(OUT / 'guard.npy')), ground()[2]
    seen, found = {}, {}
    for name in Q.FILES:
        v = Q.finished(name)
        found[name] = p.pieces(v)
        if name == 'second':
            broad = blur(v[..., 1], 6.)
        print(f'\n{name}: pieces with an edge over the part', edged(found[name]), '; on guarded px too', edged(found[name], bar=False))
        for r, (x, y, _) in Q.ROWS.items():
            seen[name, r] = asked(found[name], r, x - AT[0], y - AT[1])
            print(f'   row {r}: found, share of the box, kind, size over the box, an edge', seen[name, r])
    lot = np.random.default_rng(316)
    i, j = np.mgrid[:SIDE, :SIDE]
    free = np.ones((SIDE, SIDE), bool)
    for x, y in NAMED:
        free &= np.hypot(i - (y - AT[1]), j - (x - AT[0])) >= 60
    free[:100] = free[-100:] = free[:, :100] = free[:, -100:] = False
    for r, (x, y, _) in Q.ROWS.items():
        x, y = x - AT[0], y - AT[1]
        like = free & (broad >= broad[y, x] * 2 / 3) & (broad <= broad[y, x] * 4 / 3) & (np.abs(away - away[y, x]) <= 20)
        a, b = np.nonzero(like)
        some = lot.permutation(len(a))[:100]
        hits = sum(asked(found['second'], r, int(b[q]), int(a[q]))[0] for q in some)
        blind = not seen['second', r][0] or seen['chosen', r][0] or hits > 5 or len(some) < 100
        print(f'row {r}: by chance found at {hits} of {len(some)}; the row is', 'BLIND' if blind else 'SEEN')
    lot, spots = np.random.default_rng(314), []
    a, b = np.nonzero(free & (broad >= STEPS))
    for q in lot.permutation(len(a)):
        if all(np.hypot(a[q] - y, b[q] - x) > 120 for x, y in spots):
            spots.append((int(b[q]), int(a[q])))
        if len(spots) == 10:
            break
    for what, some, kinds, most in (('ten by lot', spots, ('lighter', 'pink', 'greenish'), 2), ('eight clean', [(x - AT[0], y - AT[1]) for x, y in CLEAN], KINDS, 1)):
        got = [close(found['second'], x, y) for x, y in some]
        for (x, y), g in zip(some, got):
            print(f'   {what} {x + AT[0]},{y + AT[1]}', g)
        many = sum(any(g[k] for k in kinds) for g in got)
        print(f'{what}: places named', many, 'as asked' if many <= most else 'TOO MANY', '; darker at', sum(g['darker'] > 0 for g in got))


def plant(kind, sign, times, soft, bare=None):
    """What each colour is multiplied by, 120 px a side, and which px are the plant."""
    i, j = np.mgrid[-60:60, -60:60] + .5
    r = np.hypot(i, j)
    disc = lambda q: np.clip((q - r) / soft + .5, 0, 1)
    m = disc(12) - disc(6) if kind == 'ring' else disc({'round': 12, 'halo': FAR, 'broad': 30}.get(kind, 10))
    hard = (r <= 12) & (r > 6) if kind == 'ring' else r <= {'round': 12, 'halo': FAR, 'broad': 30}.get(kind, 10)
    if bare is not None:
        m, hard = m * bare, hard & bare
    return np.float32(1 + m[..., None] * sign * times / 6 * (np.float32((0, 1, 0)) if kind in ('pink', 'greenish') else 1)), hard


def has(found, kind, on, least=1):
    """Does a piece with an edge of that kind hold so many of these px, in the middle 120 of 240?"""
    m, about = found[kind]
    m = m[60:180, 60:180]
    return any(bool(about[n, 1]) and ((m == n) & on).sum() >= least for n in np.unique(m[on]) if n)


def laid(v, many):
    w = v.copy()
    w[60:180, 60:180] *= many
    return w


def places(lot, green, like, glint, away, shut, limits):
    """Places by lot for the shapes, near a glint and far from one; and px of a glint's border for the halo."""
    inside = np.zeros(like.shape, bool)
    inside[140:-140, 140:-140] = True
    i, j = np.mgrid[-FAR:FAR, -FAR:FAR] + .5
    on = np.hypot(i, j) <= FAR

    def some(where, most, ok=lambda y, x: True):
        out, (a, b) = [], np.nonzero(where)
        for q in lot.permutation(len(a)):
            y, x = int(a[q]), int(b[q])
            if all(np.hypot(y - c, x - d) > 90 for c, d in out) and ok(y, x):
                out.append((y, x))
                if len(out) == most:
                    break
        return out

    def ground_like(y, x):
        s = np.s_[y - FAR:y + FAR, x - FAR:x + FAR]
        bare = on & ~glint[s]
        return bare.sum() >= on.sum() / 2 and shut[s][bare].mean() <= .1 and any(v * 2 / 3 <= np.median(green[s][bare]) <= v * 4 / 3 for v in limits)
    free = like & inside & (away > 14) & ~shut
    return [some(free & (away <= 60), 40), some(free & (away > 60), 40)], [some(inside & glint & (cv2.erode(np.uint8(glint), eight) == 0), 80, ground_like)]


def plants():
    stands()
    shut, (arm, glint, away), t = np.load(OUT / 'guard.npy'), ground(), lights()
    lot, good = np.random.default_rng(313), {}
    for units in ('merge', 'finished'):
        fine = True
        if units == 'merge':
            p, v = Pair(np.array(t[0]), np.array(t[1]), DN, shut), arm
        else:
            p, v = Pair(shot('one'), shot('two'), STEPS, shut), Q.finished('second')
        broad = blur(v[..., 1], 6.)
        limits = [float(broad[y - AT[1], x - AT[0]]) for x, y, _ in Q.ROWS.values()]
        like = np.zeros(broad.shape, bool)
        for q in limits:
            like |= (broad >= q * 2 / 3) & (broad <= q * 4 / 3)
        base = p.pieces(v)
        print(f'\nIN {units.upper()} PX. Light at the rows', np.round(limits, 1).tolist(), '; pieces with an edge over the part', edged(base))
        moved = cv2.warpAffine(p.pair, np.float32([[1, 0, .5], [0, 1, .5]]), (SIDE, SIDE), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
        sharper = np.maximum(p.pair + (blur(p.pair, .8) - blur(p.pair, 3.)) / 2, 0)
        for what, u in (('moved by half a px', moved), ('blurred by 1 px', blur(p.pair, 1.)), ('with its finest drawing half as strong again', sharper)):
            got = edged(p.pieces(u))
            ok = sum(got.values()) <= 2
            fine &= ok
            print('MUST STAY SILENT: the pair', what, got, 'as asked' if ok else 'NAMED')
        if units == 'merge':
            model = np.array(np.load(F.OUT / 'crops.npz')['noise'])[0]
            grain = np.random.default_rng(301).normal(0, 1, v.shape).astype(np.float32) * np.sqrt(model[0] + model[1] * np.maximum(v, 0), dtype=np.float32) / 3
            got, new = p.pieces(v + grain), 0
            for k in KINDS:
                old = cv2.dilate(np.uint8(base[k][0] > 0), np.ones((11, 11), np.uint8)) > 0
                m, about = got[k]
                new += sum(bool(about[n, 1]) and not about[n, 2] and old[m == n].mean() < .5 for n in np.unique(m[m > 0]))
            fine &= new <= 2
            print('MUST STAY SILENT: arm 1 with a third of one shot\'s grain, new pieces', new, 'as asked' if new <= 2 else 'NAMED')
        shapes, halos = places(lot, v[..., 1], like, glint, away, shut, limits)
        for kind in ('round', 'ring', 'pink', 'greenish', 'halo', 'broad'):
            sides, src = (halos if kind == 'halo' else shapes), (p.pair if kind == 'broad' else v)
            taken, drawn = [], 0
            for side in sides:
                many = 0
                for y, x in side:
                    if many == 20 // len(sides):
                        break
                    s = np.s_[y - 120:y + 120, x - 120:x + 120]
                    sign = {'pink': -1, 'greenish': 1, 'halo': 1, 'broad': -1}.get(kind, 1 if many % 2 else -1)
                    want = kind if kind in ('pink', 'greenish') else 'lighter' if sign > 0 else 'darker'
                    bare = ~glint[s][60:180, 60:180] if kind == 'halo' else None
                    drawn += 1
                    if not has(p.cut(s).pieces(src[s]), want, plant(kind, sign, 1, 1.5, bare)[1]):
                        taken.append((s, sign, want, bare))
                        many += 1
            out = drawn - len(taken)
            enough = len(taken) == 20 and out <= drawn / 4
            print(f'{kind}: places drawn {drawn}, left out {out}, taken {len(taken)}', '' if enough else 'NO MEASURE')
            fine &= enough
            for soft, times in ((SOFT, .9),) if kind == 'broad' else ((1.5, 1.), (1.5, .5), (SOFT, 1.)):
                hits = told = 0
                for s, sign, want, bare in taken:
                    many, on = plant(kind, sign, times, soft, bare)
                    got = p.cut(s).pieces(laid(src[s], many))
                    hits += has(got, want, on, 1 if soft == SOFT else on.sum() / 2)
                    told += (got[want][0][60:180, 60:180][on] > 0).mean() >= .5
                ok = hits <= 2 if soft == SOFT else hits >= 18 if times == 1 else True
                fine &= ok
                print(f'   border {soft} px, strength {times}: {"named with an edge" if soft == SOFT else "found"} {hits} of {len(taken)}; over half of it told, edge or none, {told};', 'told only' if times == .5 else 'as asked' if ok else 'NOT AS ASKED', flush=True)
        good[units] = bool(fine)
    print('\nPLANTS AND CONTROLS HOLD', good)


def made():
    """Made ground of 480 px: broad drawing and grain, the shots two draws of it. The program must find each plant and no soft one."""
    lot = np.random.default_rng(1)
    i, j = np.mgrid[:480, :480]
    v = np.float32(60 + 20 * np.sin(i / 17.) * np.cos(j / 23.))[..., None] * np.float32((.8, 1, .9))
    draw = lambda s: (v + lot.normal(0, s, v.shape)).astype(np.float32)
    p, u = Pair(draw(3), draw(3), DN, np.zeros(v.shape[:2], bool)), draw(1)
    right = sum(edged(p.pieces(u)).values()) == 0
    s = np.s_[120:360, 120:360]
    for kind in ('round', 'ring', 'pink', 'greenish', 'halo'):
        for sign in ((-1,) if kind == 'pink' else (1,) if kind in ('greenish', 'halo') else (1, -1)):
            want = kind if kind in ('pink', 'greenish') else 'lighter' if sign > 0 else 'darker'
            got = []
            for soft in (1.5, SOFT):
                many, on = plant(kind, sign, 1., soft)
                got.append(has(p.cut(s).pieces(laid(u[s], many)), want, on, 1 if soft == SOFT else on.sum() / 2))
            print('made', kind, sign, ': sharp found', got[0], ', soft named', got[1])
            right &= got == [True, False]
    print('the made ground', 'ALL RIGHT' if right else 'WRONG')


if __name__ == '__main__':
    {'made': made, 'shots': shots, 'null': null, 'rows': rows, 'plants': plants}[sys.argv[1]]()
