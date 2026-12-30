"""Part 1 of pass-lines.md: the measure on scenes whose truth is known. Nothing of a real animal is read.

Run: python -B scene.py numpy     b's bright patches, c, d, h and the proof of the straight rows; no program is started
     python -B scene.py card      a, b, e, f on the engine's own fold; with ARRAYS the folder of the bench of tb-arrays b121455b0 (git archive), and BENCH_STORE, BENCH_PROGRAM, BENCH_LOCKS"""
import os
import pathlib
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), os.environ['ARRAYS'] + '/scripts', os.environ['ARRAYS'] + '/experiments/agent-toolbox-build/arrays']
import colours as drawn
import measure as m

BARE = (1, 1, 1), 0.                            # the scene's planes have the whole noise of one shot in each px, and no softness
NOISE = drawn.READ ** 2, drawn.GAIN
NAMES = 'red', 'green', 'blue'
GROUND = np.float32(drawn.GROUND * np.ones(3))
met = {}


def says(line, good, words):
    met.setdefault(line, []).append(bool(good))
    print(f'   {"met    " if good else "NOT MET"} {line}: {words}')


def noisy(light, seed):
    return np.float32(light + np.random.default_rng(seed).standard_normal(light.shape, np.float32) * np.sqrt(NOISE[1] * light + NOISE[0]))


def texture(shape, seed, t):
    """Drawing that `Drawing` reads as `t` in a plane where it is sharp, in steady light."""
    a = m.blur(np.random.default_rng(seed).standard_normal(shape, np.float32), 1.)
    return a * np.float32(np.sqrt(t * m.left(0)) / m.fine(a)[8:-8, 8:-8].std())


def lit(light, a):
    """Light with `a` laid on it in steady light."""
    v = m.steady(np.float32(light), *NOISE) + a
    return np.maximum(v, 0) ** 2 * np.float32(NOISE[1] / 4) - np.float32(NOISE[0] / NOISE[1])


def flat():
    print('c, h. flat ground with noise')
    level = GROUND * np.ones((640, 640, 1), np.float32) * np.linspace(.5, 4, 640, dtype=np.float32)[:, None, None]
    rows = lambda k: (np.arange(640) + 5 * k) % 12 < 2
    for n in (12, 180):
        read = lambda k: noisy(level, [5, k])
        d = m.Drawing(read, n, NOISE, m.Rest(rows=rows), grain=BARE, pictures=False)
        many = d.best[..., 0].size
        strong, weak = [int((d.best[..., c] >= m.STRONG).sum()) for c in range(5)], [int((d.best[..., c] >= m.WEAK).sum()) for c in (1, 3)]
        says('c', max(strong) <= many / 1000 and max(weak) <= many / 100, f'{n} planes, {many} cells: t of 4 or more {strong}, green t of 1 or more {weak}, greatest {d.best.max():.2f}')
        quiet, wrong = d.unshared(), d.unshared(2)
        says('h', (quiet > .8).all() and (quiet < 1.25).all(), f'not shared over the noise, bands of light down, layers across {np.round(quiet, 3).tolist()}')
        says('h must fail', (wrong[2] < .8).all(), f'the slope doubled {np.round(wrong, 3).tolist()}')


def resting():
    print('d. 20 false lights at one site of the sensor in all planes')
    level, n = GROUND * np.ones((400, 1000, 1), np.float32), 180
    lot = np.random.default_rng(6)
    spots = lot.permutation(20 * 18)[:20]
    at = [(40 + 16 * (s // 18), 40 + 28 * (s % 18), 2 * (q % 2)) for q, s in enumerate(spots)]
    for step in (0, 2):
        def hot(k):
            p = noisy(level, [6, k])
            for i, j, c in at:
                p[i:i + 2, j + step * k:j + step * k + 2, c] += 900
            return p
        for name, lies in (('both tests', m.Rest((0, step))), ('the old test alone', m.Rest())):
            d = m.Drawing(hot, n, NOISE, lies, grain=BARE, pictures=False)
            asked = int(d.asked[..., [0, 2]].sum())
            words = f'moving {step} px a plane, {name}: {asked} cells asked, greatest t {d.best.max():.0f}, the sensor\'s {int((d.why == 5).sum())}, does not rise {int((d.why == 4).sum())}'
            if name == 'both tests':
                says('d', asked == 0, words)
            elif step:
                says('d must fail', asked > 0, words)
            else:
                print('          ', words)


def bright():
    print('g. bright places')
    n, size = 40, 256
    a = texture((size, size), 3, 40)
    same = np.random.default_rng(8).standard_normal((size, size), np.float32)
    level = np.float32([5000, 30000, 5000]) * np.ones((size, size, 1), np.float32)

    def cut(k):                                                                 # all three colours have the drawing, and green is cut off at white
        p = np.stack([lit(level[..., c], m.disc(a, .87 * abs(k - 20))) for c in range(3)], 2)
        return np.minimum(noisy(p, [7, k]), m.FULL)
    half = np.float32([.76, .4, .3]) * m.FULL * np.ones((size, size, 1), np.float32)

    def twice(k):                                                               # planes 20 and 21 hold the same noise in red, 20 times too strong
        p = noisy(half, [9, k])
        if k in (20, 21):
            p[..., 0] = half[..., 0] + same * np.sqrt(20 * (NOISE[0] + NOISE[1] * half[..., 0]))
        return p
    for name, read in (('green cut off at white', cut), ('two neighbours with the same noise', twice)):
        d = m.Drawing(read, n, NOISE, grain=BARE, pictures=False)
        with_line = int(((d.kinds[..., [0, 2]] == 0) & d.asked[..., [0, 2]]).sum())
        d.bright[:] = False
        d._told()
        without = int(((d.kinds[..., [0, 2]] == 0) & d.asked[..., [0, 2]]).sum())
        says('g', with_line == 0, f'{name}: {with_line} cells named alone')
        says('g must fail', without > 0, f'{name}, without the line for bright cells: {without} cells named alone')


def straightened():
    print('the proof of the straight rows: the sharp shot as written, in the merge\'s place')
    n, shape = 40, (384, 384)
    a = texture(shape, 4, 24)
    rows = lambda k: (np.arange(shape[0]) + 5 * k) % 12 < 2
    level = GROUND * np.ones((*shape, 1), np.float32)

    def read(k):
        soft = m.disc(a, .87 * abs(k - 20))
        p = noisy(np.stack([lit(level[..., c], soft) for c in range(3)], 2), [10, k])
        bad = np.nonzero(rows(k))[0]
        p[bad, :, 2] = .5 * (p[np.maximum(bad - 3, 0), :, 2] + p[np.minimum(bad + 3, shape[0] - 1), :, 2])      # what the camera works out by itself
        return p
    d = m.Drawing(read, n, NOISE, m.Rest(rows=rows), grain=BARE)
    shot = read(20)
    for both in (True, False):
        up, got = d.times(shot, both), []
        for c in range(1, 5):
            where = np.zeros(d.why.shape, bool)
            where[..., c] = (d.sharp[..., c] == 20) & ~d.edge
            got.append(d.over(up, where)[0])
        words = f'green, blue, the same with straight rows {np.round(got, 3).tolist()}; best t {np.round([np.median(d.best[2:-2, 2:-2, c]) for c in range(1, 5)], 1).tolist()}'
        if both:
            says('straight rows', all(1 <= round(v, 2) <= 1.06 for v in got) and abs(got[1] - got[0]) < .02 and abs(got[3] - got[2]) < .02, words)
        else:
            says('straight rows must fail', abs(got[3] - 1) > .02, 'only the shot straightened: ' + words)


def inside(shape, n):
    """The cells that lie wholly in tile n, 20 px from its edge."""
    y, x = (np.arange(s) * m.CELL for s in shape)
    return ((y >= 40) & (y + m.CELL <= 160))[:, None] & ((x >= 40 + 200 * n) & (x + m.CELL <= 160 + 200 * n))


def truth(picture, clean, here, c, noise=NOISE):
    """The slope on the sharp plane without its noise, over the cells `here`: no word of the measure under test but its band."""
    a, b = (m.fine(m.steady(np.float32(v[..., c]), *noise)) for v in (picture, clean))
    here = m.spread(here)
    a, b = (v[:here.shape[0], :here.shape[1]][here] for v in (a, b))
    return float((a * b).sum() / (b * b).sum())


def one(d, c, here):
    where = np.zeros(d.why.shape, bool)
    where[..., c] = here & d.asked[..., c]
    return where


def tiles():
    from bench import fold, stack_from
    planes, clean = drawn.scene([(1, 0, 0), (0, 1, 0), (0, 0, 1)])
    w = stack_from(planes, white=drawn.WHITE, noise=(drawn.GAIN, drawn.READ), what='three textures, each in one colour alone, that a program drew')
    d = m.Drawing(lambda k: np.float32(planes[k]), len(planes), NOISE, grain=BARE)
    sharp = [np.float32(planes[k]) for k in drawn.SHARP]
    print('a, e. kept of the tile\'s own colour, and the scene\'s own truth')
    for name in ('merge, card', 'average of all', 'its sharp plane', 'that blurred 1.2 px'):
        for n, c in enumerate(NAMES):
            p = fold(w).light if name == 'merge, card' else np.mean(planes, 0) if name == 'average of all' else sharp[n] if name == 'its sharp plane' else m.blur(sharp[n], 1.2)
            here = inside(d.grid, n)
            got, mid, many = d.over(d.times(p), one(d, n, here))
            true = truth(p, clean[drawn.SHARP[n]], here, n)
            good = {'merge, card': abs(got - true) <= .05 and (n != 1 or .95 <= got <= 1.05), 'average of all': abs(got - true) <= .05, 'its sharp plane': .95 <= got <= 1.10}.get(name, got < .8)
            says('a' if name == 'merge, card' else 'e', good, f'{name:20} {c:6} {got:6.3f}, truth {true:6.3f}, median cell {mid:6.3f}, {many} cells')
    for n, c in enumerate(NAMES):
        here = inside(d.grid, n)
        alone = [int(((d.kinds[..., q] == 0) & d.asked[..., q] & here).sum()) for q in (0, 2)]
        good = sum(alone) == 0 if n == 1 else alone[n // 2] >= .9 * here.sum()
        says('b', good, f'{c} tile: {alone[0]} cells of red and {alone[1]} of blue named alone, of {int(here.sum())}; t in its colour {np.median(d.best[here][:, n]):.1f}')


def strengths():
    print('a, at the strengths of the scene that chooses')
    from bench import fold, stack_from
    import twin
    n, lot = 40, np.random.default_rng(29)
    tiles, what = [], []
    for c in range(3):
        for q, t in enumerate(twin.STRENGTHS):
            tiles.append(twin.Tile(c, q, [t if v == c else 0 for v in range(3)], [int(lot.integers(10, 30))] * 3, 100 + 10 * c + q))
            what.append((c, t))
    size = (2 * twin.EDGE + 3 * twin.STEP, 2 * twin.EDGE + 4 * twin.STEP)

    def light(k):
        out = np.ones((*size, 3), np.float32) * twin.GROUND
        for tile in tiles:
            tile.lay(out, k)
        return out
    dark, slope = twin.NOISE
    planes = [(lambda p: p + twin.soft_noise(np.random.default_rng([44, k]), p.shape) * np.sqrt(np.float32(dark) + np.float32(slope) * p))(light(k)) for k in range(n)]
    w = stack_from(planes, white=drawn.WHITE, noise=(slope, float(np.sqrt(dark))), what='one colour alone at four strengths, that a program drew')
    d, merge = m.Drawing(lambda k: planes[k], n, twin.NOISE), fold(w).light
    y, x = (np.arange(s) * m.CELL for s in d.grid)
    for tile, (c, t) in zip(tiles, what):
        here = ((y >= tile.y + 16) & (y + 32 <= tile.y + twin.TILE))[:, None] & ((x >= tile.x + 16) & (x + 32 <= tile.x + twin.TILE))
        got, mid, many = d.over(d.times(merge), one(d, c, here))
        true = truth(merge, light(tile.sharp[c]), here, c, twin.NOISE)
        says('a', abs(got - true) <= .05, f'{NAMES[c]:6} t {t:4}: kept {got:6.3f}, truth {true:6.3f}, {many} of {int(here.sum())} cells asked')


def ladder():
    print('f. the same detail in green at a part of its strength: t of green, the kinds, kept of red and of blue. No line hangs on it')
    from bench import fold, stack_from
    for part in (0, .05, .1, .2, .35, .5, 1):
        planes, _ = drawn.scene([(1, part, 0), (0, part, 1)] * 3, seed=int(part * 100) + 2)
        w = stack_from(planes, white=drawn.WHITE, noise=(drawn.GAIN, drawn.READ), what='textures in red and in blue with a part of them in green, that a program drew')
        d, out = m.Drawing(lambda k: np.float32(planes[k]), len(planes), NOISE, grain=BARE), []
        up = d.times(fold(w).light)
        for c in (0, 2):
            where = one(d, c, sum(inside(d.grid, n) for n in range(6) if n % 2 == c // 2).astype(bool))
            out.append(f'{NAMES[c]} {d.over(up, where)[0]:.3f} of {where.sum()} cells, kinds {np.bincount(d.kinds[where], minlength=4).tolist()}')
        here = sum(inside(d.grid, n) for n in range(6)).astype(bool)
        print(f'   {part:4}: t of green {np.median(d.best[..., 1][here]):6.2f}   ' + '   '.join(out))


if __name__ == '__main__':
    for work in {'numpy': (flat, resting, bright, straightened), 'card': (tiles, strengths, ladder)}[sys.argv[1]]:
        work()
    if sys.argv[1] == 'card':
        assert __import__('bench.judge', fromlist=['GRAIN']).GRAIN == m.GRAIN
    print('\n' + '; '.join(f'{k}: {"met" if all(v) else "NOT MET"}' for k, v in met.items()))
    sys.exit(0 if all(map(all, met.values())) else 1)
