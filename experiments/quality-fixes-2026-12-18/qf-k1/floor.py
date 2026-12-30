"""Part 1: who wrote the dark px at three places, and how low does the spread between planes put the least of them? Lines: pass-lines-1.md.

    python -B floor.py made      the made stacks, which must pass and fail as the lines say
    python -B floor.py read      the least and the greatest of all planes over the part, and every plane round each place
    python -B floor.py sharp     the sharp plane of each px (the bench's sharpest)
    python -B floor.py share     lines 2 and 2b. No fold is opened. What it says is committed before the next two
    python -B floor.py fold      arm 1 once more without its last clamp, with its turn in the queue
    python -B floor.py count     lines 1 and 3, and the ten places by lot

It reads the kept window and the two folds of qf-strayplanes, and writes into this lane's scratch alone."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
import os                                                                       # noqa: E402
import pathlib                                                                  # noqa: E402
import types                                                                    # noqa: E402
sys.dont_write_bytecode = True
MINE, LOCKS = pathlib.Path('G:/strehl-work/qf-k1'), pathlib.Path(r'C:\strehl-scratch\impl\locks')
PROGRAM = 'G:/strehl-work/help-run/bin/strehl-main-9deea64dc.exe'
os.environ.update(BENCH_STORE=str(MINE / 'store'), BENCH_HOME=str(MINE / 'store'), BENCH_LANE='qf-k1', BENCH_LOCKS=str(LOCKS), BENCH_PROGRAM=PROGRAM,
                  STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2',
                  LOCALAPPDATA=str(MINE / 'local'), APPDATA=str(MINE / 'local'), TEMP=str(MINE / 'tmp'), TMP=str(MINE / 'tmp'))


def no_flag():
    if list(LOCKS.glob('*.flag')):
        sys.exit('a flag stands: nothing was started')


no_flag()
import numpy as np                                                              # noqa: E402
import cv2                                                                      # noqa: E402
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
OUT, WINDOW, FOLDS = MINE / 'p1', 'G:/strehl-work/qf-mends2/store-clean/14889b9a5701f28257c2f7ca', pathlib.Path('G:/strehl-work/qf-strayplanes/d1')
DEPTH = 'G:/strehl-work/qf-mends2/edges-whole-2/rim-depth.npy'
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
AT, SIDE, N = (3328, 2816), 2080, 131
THREE = {'(ii)': (4898, 3593), 'lost': (3639, 4559), 'kept': (3670, 4760)}
LEADS = {'haze': (5041, 3535), 'stump': (4995, 3649), 'strip': (4294, 3641), 'sliver': (3914, 3586), '(i)': (4045, 3560)}
LOTS = {f'lot {x},{y}': (x, y) for x, y in ((4157, 3274), (3683, 4251), (3476, 4408), (4170, 4725), (3430, 3051), (3530, 4676), (4801, 3186), (3470, 4071))}
PLACES = THREE | LEADS | LOTS
BY_LOT = ('lost', 'kept', *LOTS)
R, MID, DISC, WIDE = 48, 8, 25, 3.                                              # px: half a crop, the middle, the whole place, the blur by which the lead read its light
SAME, SHARE, PART, NEAR, RATIO, DRAWS = .001, .8, .3, .5, (.75, 4 / 3), 40      # DN; the bars of lines 1 and 2; how often the spread is drawn
LEFT, AGREE = (.4, 1.1), 1.25                                                   # line 2b
ONE, TEN = .25, .5                                                              # a dark plane: one holds over so much of the least values, or ten in a row
MODEL = [[1.7795560359954834, .40400001406669617]] * 3
g = lambda v: cv2.GaussianBlur(np.ascontiguousarray(v, np.float32), (0, 0), WIDE)
i, j = np.mgrid[-R:R, -R:R]
mid, disc = np.hypot(i, j) <= MID, np.hypot(i, j) <= DISC
of = lambda v, d=2: [round(float(q), d) for q in np.median(v[mid], 0)]
said = lambda v, d=2: [round(float(q), d) for q in v]


def opened():
    from bench import window
    w = window(WINDOW).inner
    assert tuple(w.where(0, 0)) == AT and w.shape == (SIDE, SIDE) and list(w.numbers) == list(range(N))
    return w


def cut(x, y):
    return np.s_[y - AT[1] - R:y - AT[1] + R, x - AT[0] - R:x - AT[0] + R]


def model(noise, light):
    """The variance that the injected model gives a px of a plane of four shots, DN squared: the model is of one sample, and green is taken as the mean of two."""
    lines = np.array(noise, np.float32)
    return (lines[:, 0] + lines[:, 1] * np.maximum(light, 0)) * np.float32((1, .5, 1))


def g3(u):
    return np.stack([g(q) for q in u])


def shares(u, noise):
    """What the placing left of that variance, [plane, colour]: each plane's own, from its differences with the two beside it. Two of the three pairs hold the plane and one does not."""
    one = np.zeros((41, 41), np.float32)
    one[20, 20] = 1
    keeps = float(((one - g(one)) ** 2).sum())
    fine = [q - g(q) for q in u]
    apart = lambda a, b: ((fine[a] - fine[b])[disc] ** 2).mean(0)
    out = np.empty((len(u), 3))
    for k in range(len(u)):
        a, b = [q for q in (k - 1, k + 1, k - 2, k + 2) if 0 <= q < len(u)][:2]
        out[k] = np.maximum(apart(k, a) + apart(k, b) - apart(a, b), 0) / 2 / keeps / model(noise, g(u[k]))[disc].mean(0)
    return out


def foretold(u, noise, share, times=1., seed=1):
    """The blurred light of the least of all planes, if each were its own broad light and a spread of `share` of the model's variance, in whole DN. No drawing is in it."""
    lot, smooth = np.random.default_rng(seed), g3(u)
    spread = np.sqrt(np.stack([model(noise, q) for q in smooth]) * np.float32(share * times)[:, None, None, :])
    out = 0
    for _ in range(DRAWS):
        least = np.full(smooth.shape[1:], np.inf, np.float32)
        for s, d in zip(smooth, spread):
            np.minimum(least, np.rint(s + d * lot.standard_normal(s.shape, np.float32)), out=least)
        out = out + g(least) / DRAWS
    return out


def line2(u, noise, share, least):
    """How far the blurred least lies under the least of the blurred planes, in the middle: found; and foretold by the spread, by a quarter and by four times of its variance, and by the whole model."""
    low = g3(u).min(0)
    depth = lambda v: np.median((low - v)[mid], 0)
    return [depth(g(least))] + [depth(foretold(u, noise, share, t)) for t in (1., .25, 4.)] + [depth(foretold(u, noise, np.ones_like(share)))]


def outside(v, low, high):
    """How many values lie under the least and over the greatest, and by how much at the most, DN"""
    a, b = low - v, v - high
    return int((a > SAME).sum()), round(float(a.max()), 4), int((b > SAME).sum()), round(float(b.max()), 4)


def holders(u, least):
    """Which planes hold the least in the middle, a share a colour; and the word for it."""
    on = (u <= least + SAME)[:, mid]                                            # plane, px, colour
    part = (on / on.sum(0)).mean(1)
    ten = np.stack([np.convolve(p, np.ones(10), 'valid') for p in part.T])
    word = ['a dark plane' if p.max() > ONE or t.max() > TEN else 'many' for p, t in zip(part.T, ten)]
    return word, [(int(p.argmax()), round(float(p.max()), 2), f'{int(t.argmax())} to {int(t.argmax()) + 9}', round(float(t.max()), 2), int((p > 0).sum())) for p, t in zip(part.T, ten)]


def made():
    from bench.why import written
    lot, light = np.random.default_rng(7), np.float32((7.8, 19.7, 11.9))
    right = []

    def ask(word, ok):
        right.append(bool(ok))
        print('  ', word, 'RIGHT' if ok else 'WRONG', flush=True)

    def planes(share, lights=light):
        lights = np.broadcast_to(lights, (N, 3))
        return np.stack([np.rint(q + np.sqrt(model(MODEL, q) * s) * lot.standard_normal((2 * R, 2 * R, 3), np.float32)) for q, s in zip(lights, np.broadcast_to(share, N))]).astype(np.float32)

    def ratios(u, low):
        f = line2(u, MODEL, shares(u, MODEL), low)
        over = [q / f[0] for q in f[1:4]]
        print('   found, DN', said(f[0]), '; foretold over it', said(over[0]), 'a quarter of the variance', said(over[1]), 'four times', said(over[2]))
        return over

    print('EVEN: .7 of the variance, whole DN')
    u = planes(.7)
    low, high, mean = u.min(0), u.max(0), u.mean(0)
    at = [round(float((np.abs(mean - low)[mid][:, c] <= SAME).mean()), 3) for c in range(3)]
    out = outside(mean, low, high)
    ask(f'a plain mean: outside {out}, at the least {at}', out[0] == out[2] == 0 and max(at) <= .02)
    out = outside(low, low, high)
    ask(f'filled with the least: outside {out}', out[0] == out[2] == 0)
    plant = mean.copy()
    plant[mid] = low[mid] - 3
    out = outside(plant, low, high)
    ask(f'591 values laid 3 DN under: {out}', mid.sum() * 3 == 591 and out[0] == 591 and abs(out[1] - 3) < .001 and out[2] == 0)
    who = written(types.SimpleNamespace(light=np.clip(plant, low, high), chosen=[np.ones(mean.shape[:2])]), types.SimpleNamespace(light=plant))
    ask('written by the lower clamp on just those', ((who == 2) == mid[..., None]).all())
    s = np.median(shares(u, MODEL), 0)
    ask(f'the share, .7 was put in: {said(s, 3)}', np.abs(s - .7).max() <= .05)
    over = ratios(u, low)
    ask('foretold over found', (np.abs(over[0] - 1) <= .1).all() and (over[1] < .75).all() and (over[2] > 4 / 3).all())
    word = holders(u, low)
    ask(f'which planes hold the least: {word}', word[0] == ['many'] * 3)
    print('UNEQUAL: half the planes .4, half 1')
    put = np.where(lot.permutation(N) % 2, .4, 1.)
    u = planes(put)
    low, s = u.min(0), shares(u, MODEL)
    a, b = np.median(s[put < .5], 0), np.median(s[put > .5], 0)
    ask(f'the two kinds: {said(a, 3)} {said(b, 3)}', np.abs(a - .4).max() <= .1 and np.abs(b - 1).max() <= .1)
    ask('foretold over found', (np.abs(ratios(u, low)[0] - 1) <= .1).all())
    word = holders(u, low)
    ask(f'which planes hold the least: {word}', word[0] == ['many'] * 3)
    print('ONE PLANE 5 DN DARKER, the 41st')
    lights = np.tile(light, (N, 1))
    lights[40] -= 5
    u = planes(.7, lights)
    word = holders(u, u.min(0))
    ask(f'which planes hold the least: {word}', word[0] == ['a dark plane'] * 3)
    print('ALL RIGHT' if all(right) else 'NOT ALL RIGHT: nothing real is counted')


def read():
    w = opened()
    low, high = np.full((SIDE, SIDE, 3), np.inf, np.float32), np.full((SIDE, SIDE, 3), -np.inf, np.float32)
    crops = {n: np.empty((N, 2 * R, 2 * R, 3), np.float32) for n in PLACES}
    luma = {n: np.empty(N) for n in PLACES}                                     # the variance that the merge reckons with in the middle, for the green luma
    whole = 0
    for k in range(N):
        v, r = (np.ascontiguousarray(q, np.float32) for q in w._both(k))
        np.minimum(low, v, out=low), np.maximum(high, v, out=high)
        whole += float((v == np.rint(v)).mean()) / N
        for n, p in PLACES.items():
            crops[n][k], luma[n][k] = v[cut(*p)], np.median(r[cut(*p)][mid])
    np.save(OUT / 'low.npy', low), np.save(OUT / 'high.npy', high)
    np.savez(OUT / 'crops.npz', noise=np.array(w.about['noise']), **crops)
    np.savez(OUT / 'luma.npz', **luma)
    print('kept; whole DN', round(whole, 4), '; the lowest value', float(low.min()), '; the model of this stack, from the window:', w.about['noise'])


def sharp():
    from bench import sharpest
    s = sharpest(opened())
    np.savez(OUT / 'sharp.npz', plane=s.plane['all'], times=s.times['all'], told=s.told)
    print(s)


def pair_of(s, x, y):
    """The first of the lead's own sharp pair in the middle. Changed after `share` and before the fold: the bench's sharpest, which the lines name, takes the blurred disc of a glint at (ii), plane 12."""
    return min(int(np.median(np.load(DEPTH, mmap_mode='r')[cut(x, y)][mid])), N - 2)


def bench_pair(s, x, y):
    x, y, r = (x - AT[0]) // 2, (y - AT[1]) // 2, R // 2
    plane = s[y - r:y + r, x - r:x + r].repeat(2, 0).repeat(2, 1)
    return min(int(np.median(plane[mid])), N - 2)


def share():
    z, s, luma = np.load(OUT / 'crops.npz'), np.load(OUT / 'sharp.npz')['plane'], np.load(OUT / 'luma.npz')
    noise = z['noise']
    met, fair = {}, {}
    for n, p in PLACES.items():
        u, f = z[n], pair_of(s, *p)
        least, low, own = u.min(0), g3(u).min(0), shares(u, noise)
        t, m = line2(u, noise, own, least), np.median(own, 0)
        print(f'\n{n} {p[0]},{p[1]}: the sharp pair {f} {f + 1} of', of(g(u[f:f + 2].mean(0))), '| least of the blurred planes', of(low), '| the blurred least', of(g(least)), '| foretold', said(np.median(low[mid], 0) - t[1]))
        print('   share, the middle over the planes', said(m), 'at 10 and 90 in 100', said(np.percentile(own, 10, 0)), said(np.percentile(own, 90, 0)), '| most over least of the three colours', round(float(m.max() / max(m.min(), 1e-9)), 2))
        at = model(noise, g(u[f]))[mid].mean(0)
        print('   at the sharp plane: the model, a px', said(at), '; the merge reckons with', round(float(luma[n][f]), 2), 'for the green luma, a cell')
        over = [q / t[0] for q in t[1:]]
        print('   found', said(t[0]), 'foretold', said(t[1]), 'over found', said(over[0]), '| a quarter of the variance', said(over[1]), 'four times', said(over[2]), '| the whole model', said(over[3]))
        if n in THREE:
            inside = lambda r: (r >= RATIO[0]) & (r <= RATIO[1])
            met[n] = inside(over[0])
            fair[n] = not (inside(over[1]) | inside(over[2])).any()
            good = (m >= LEFT[0]).all() and (m <= LEFT[1]).all() and m.max() / m.min() <= AGREE
            print('   LINE 2', met[n].tolist(), '' if fair[n] else 'CANNOT TELL: a quarter or four times passes', '| LINE 2b', bool(good), flush=True)
    six, nine = int(met['(ii)'].sum() + met['lost'].sum()), int(sum(v.sum() for v in met.values()))
    print('\nLINE 2:', six, 'of 6 and', nine, 'of 9;', 'cannot tell' if not all(fair.values()) else 'MET' if six >= 5 and nine >= 7 else 'MISSED')



def middle():
    """AFTER THE FACT, no line: line 2 once more, with the middle share of the colour given to every plane whose own is under .3 or over 1. The estimate of `share` reads 0 for a plane where the shots beside it differ in more than noise."""
    z = np.load(OUT / 'crops.npz')
    for n in PLACES:
        u, noise = z[n], z['noise']
        own = shares(u, noise)
        m, off = np.median(own, 0), (own < .3) | (own > 1)
        t = line2(u, noise, np.where(off, m, own), u.min(0))
        print(n, 'planes given the middle share', off.sum(0).tolist(), '| foretold over found', said(t[1] / t[0]), '| a quarter of the variance', said(t[2] / t[0]), 'four times', said(t[3] / t[0]), flush=True)


def fold():
    import hashlib
    import json
    import time
    from bench import fold as merge, render
    f = OUT / 'sum-1.npz'
    assert not f.exists(), 'that fold stands'
    w = opened()
    with render.held('qf-k1 arm 1 without its clamp', need=14):
        no_flag()
        t = time.time()
        a = merge(w, HAZE, without='clamp', on='processor', filled_by=w.build)
        t = time.time() - t
    np.savez(f, light=np.asarray(a.light, np.float32))
    told = {'fold': 'arm 1 without its last clamp', 'switches given': HAZE, 'without': 'clamp', 'on': 'processor', 'seconds': round(t, 1), 'program': hashlib.sha256(pathlib.Path(PROGRAM).read_bytes()).hexdigest(), 'said': str(a),
            'about': {k: v for k, v in (getattr(a, 'about', None) or {}).items() if k in ('recipe', 'processor', 'same_build', 'filled_by', 'build')}}
    (OUT / 'fold-1.json').write_text(json.dumps(told, indent=1, default=str), 'utf-8')
    print(json.dumps(told, indent=1, default=str))


def count():
    from bench.why import written
    low, high = np.load(OUT / 'low.npy', mmap_mode='r'), np.load(OUT / 'high.npy', mmap_mode='r')
    z, s, arms = np.load(OUT / 'crops.npz'), np.load(OUT / 'sharp.npz')['plane'], {}
    for a in '12':
        with np.load(FOLDS / f'arm-{a}.npz') as f:
            arms[a] = f['light']
            chosen = f['chosen'].astype(np.float32).max(0) if a == '1' else chosen
        print('LINE 3, arm', a, ': values under the least, most, over the greatest, most, of', arms[a].size, outside(arms[a], low, high), flush=True)
        print('   at the least, over the whole part, red green blue', [round(float((np.abs(arms[a][..., c] - low[..., c]) <= SAME).mean()), 3) for c in range(3)])
    total = np.load(OUT / 'sum-1.npz')['light']
    off = np.abs(np.clip(total, low, high) - arms['1'])
    print('THE FOLD WITHOUT THE CLAMP, held between the least and the greatest, against arm 1: most', float(off.max()), 'DN; values off by over .001:', int((off > SAME).sum()))
    assert off.max() <= SAME, 'it is not used'
    del off
    beside = np.roll(low, 1, 1)
    print('   held against the least of the px beside: at the least', [round(float((np.abs(arms['1'][..., c] - beside[..., c]) <= SAME).mean()), 3) for c in range(3)])
    del beside
    who = written(types.SimpleNamespace(light=arms['1'], chosen=[chosen]), types.SimpleNamespace(light=total))
    share_of = lambda on: said(on[mid].mean(0), 3)
    breaks = []
    for n, (x, y) in PLACES.items():
        q, u = cut(x, y), z[n]
        f, least = pair_of(s, x, y), np.array(low[q])
        pair = g(u[f:f + 2].mean(0))
        by, fall = who[q] == 2, least - total[q]
        on = {a: np.abs(v[q] - least) <= SAME for a, v in arms.items()}
        print(f'\n{n} {x},{y}: the sharp pair {f} {f + 1} of', of(pair), '; the bench names', bench_pair(s, x, y), '| the blurred least', of(g(least)))
        print('   arm 1: written by the lower clamp', share_of(by), 'and at the least', share_of(by & on['1']), '| by the weights', share_of(who[q] == 0), 'the average', share_of(who[q] == 1), 'the upper clamp', share_of(who[q] == 3))
        print('   the sum lay under the least by, DN, 10 50 90 in 100', [said(np.percentile(fall[..., c][mid & by[..., c]], (10, 50, 90)), 1) if (mid & by[..., c]).any() else None for c in range(3)])
        print('   light of the values that the clamp wrote, and of the rest', *([round(float(np.median(arms['1'][q][..., c][mid & (by[..., c] == t)])), 1) if (mid & (by[..., c] == t)).any() else None for c in range(3)] for t in (True, False)))
        word, held = holders(u, least)
        print('   the least is held by', word, '; the plane with most, its share, the ten in a row with most, theirs, how many planes', held)
        print('   the sharp plane itself at the least', share_of(np.abs(u[f] - least) <= SAME), '| values at the least in the whole disc, arm 1', said(on['1'][disc].mean(0), 3))
        for a, v in arms.items():
            v = v[q]
            at = (by & on['1'] if a == '1' else on[a])[mid].mean(0)
            over = np.median((g(v) - g(least))[mid], 0)
            print(f'   arm {a}: at the least', share_of(on[a]), '| merge', of(g(v)), '| over the blurred least', said(over), '| the merge lacks', of(pair - g(v)), '| the least lacks', of(pair - g(least)),
                  '' if n not in THREE else '| LINE 1 ' + ' '.join('met' if t >= SHARE and abs(o) <= NEAR else 'at the least, but the light is off' if t >= SHARE else 'in part' if t >= PART else 'missed' for t, o in zip(at, over)), flush=True)
            if n in BY_LOT:
                lacks, green = float(np.median((pair - g(v))[mid], 0)[1]), float(on[a][mid].mean(0)[1])
                ok = green >= SHARE if lacks >= 2 else green < .5 if lacks < 1 else None
                print('      by lot: green lacks', round(lacks, 2), 'and stands at the least at', round(green, 3), {True: 'as said', False: 'BREAKS IT', None: 'between, not asked'}[ok])
                breaks += [(n, a)] if ok is False else []
    print('\nBY LOT, those that break it:', breaks or 'none')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    {'made': made, 'read': read, 'sharp': sharp, 'share': share, 'middle': middle, 'fold': fold, 'count': count}[sys.argv[1]]()
