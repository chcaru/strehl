"""Lines 1, 2, 5, 10, 11 and 12 of lines.md, on the drawn scene. BENCH_STORE and BENCH_PROGRAM set, from the repository:

    python experiments/agent-toolbox-build/arrays/judge.py [the lines, as 1 5 11] [--pictures a new folder]

Lines 1 and 2 are always asked together. Every stack that it makes is taken away again at the end."""
import pathlib
import shutil
import sys

import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[3] / 'scripts'), str(HERE.parent)]
import scene as S                                                       # noqa: E402
from bench import finish, fold, made_stack, stack, stack_from, why, window                  # noqa: E402

TRUE, ON, BOTH = (S.GAIN, S.READ), ('card', 'processor'), {}
RGB = 'red', 'green', 'blue'


def made(planes, **k):
    w = stack_from(planes, **{'white': S.WHITE, 'noise': TRUE, 'what': 'the drawn scene of the lines'} | k)
    BOTH[w.folder] = w
    return w


def folds(w, **k):
    """{which of the two: its light}. Which one ran is read from the fold's own record."""
    out = {}
    for on in ON:
        a = fold(w, on=on, **k)
        ran = [o for o in ON if a.about.get(o)]
        if ran != [on]:
            print(f'NOT JUDGED on the {on}: the record says that {ran} ran')
            continue
        out[on] = a.light
    return out


def ok(v):
    return 'passed' if v else 'NOT MET'


def one_and_two(name, light, mean, tiles=range(S.N), low=(.95, .90), told=False):
    """Lines 1 and 2 on one picture."""
    g = S.ground(light, mean)
    held, rest = S.slopes(light, tiles)
    mid, least = np.median(held, 0), held.min(0)
    a, b = (.90 <= g[:, 0]).all() and (g[:, 0] <= 1.15).all(), (.90 <= g[:, 1]).all() and (g[:, 1] <= 1.25).all()
    c = (abs(g[:, 2]) <= 3).all() and (abs(g[:, 3]) <= 1e-3).all()
    d, e = ((low[0] <= mid) & (mid <= 1.05)).all(), ((low[1] <= least) & (held.max(0) <= 1.05)).all()
    row = lambda v, f='.3f': ' '.join(format(x, f) for x in v)
    said = (lambda v: '') if told else (lambda v: ' ' + ok(v))
    print(f'{name}\n    1 a {row(g[:, 0])}{said(a)}   1 b {row(g[:, 1])}{said(b)}   1 c {row(g[:, 2], "+.2f")} errors, {row(1000 * g[:, 3], "+.3f")} in 1000{said(c)}\n'
          f'    2 a {row(mid)}{said(d)}   2 b least {row(least)} most {row(held.max(0))}{said(e)}', flush=True)
    return g, held, rest


def lines_1_2(pictures):
    planes = list(S.scene())
    mean = S.average(planes)
    print('LINES 1 AND 2. Red, green, blue each time.\nThe measure itself, on pictures whose answer is known:')
    one_and_two('the average of all planes', mean, mean, told=True)
    g = S.ground(planes[3], mean)
    print(f'one plane with its noise: 1 a {g[:, 0].round(3)}, and the root of {S.N} is {S.N ** .5:.3f}')
    sharp, blurred = np.zeros((2, S.H, S.W, 3), np.float32)
    for t in range(len(S.TILES)):
        sharp[S.inner(t, 0)] = planes[S.SHARP[t]][S.inner(t, 0)]
        blurred[S.inner(t, 0)] = S.soft(planes[S.SHARP[t]], 1.2)[S.inner(t, 0)]
    own, rest = S.slopes(sharp)
    print(f'the sharp plane itself: 2 a {np.median(own, 0).round(3)}; blurred by 1.2 px: {np.median(S.slopes(blurred)[0], 0).round(3)}')
    foreign = sharp.copy()
    for t in range(S.N):
        foreign[S.inner(t, 0)] += .04 / .12 * S._texture(500 + t)[..., None] * np.float32(S.GROUND)
    print(f'2 c on the sharp plane with a foreign texture: the rest over its own {np.median(S.slopes(foreign)[1] / rest, 0).round(3)}, must be over 1.1: {ok((np.median(S.slopes(foreign)[1] / rest, 0) > 1.1).all())}')
    w = made(planes)
    print(w)
    lights = folds(w)
    for on, light in lights.items():
        _, held, left = one_and_two(f'the {on}, true noise', light, mean)
        ratio = left / rest
        print(f'    2 c the rest over the sharp plane\'s: middle {np.median(ratio, 0).round(3)}, most {ratio.max(0).round(3)} {ok((ratio <= 1.1).all())}')
        for t in range(S.N, len(S.TILES)):
            c = int(np.argmax(S.COLOURS[t]))
            print(f'    detail in {RGB[c]} alone, sharp in plane {S.SHARP[t]}: kept {S.slopes(light, [t])[0][0, c]:.3f}; the average keeps {S.slopes(mean, [t])[0][0, c]:.3f}')
    truth, light = S.clean(None), lights['card']
    print('2 d, rings, green, steps: distance from the edge (under 0 without); the mean off the truth and its spread: merge, average, sharp plane')
    three = [S.ring(v, truth) for v in (light, mean, sharp + (sharp == 0) * mean)]
    for k in range(20):
        print(f'    {2 * k - 19:+3d} px   ' + '   '.join(f'{m[k]:+7.2f} {s[k]:7.2f}' for m, s in three))
    if pictures:
        for t in (0, 9, 23):
            x, y = S.TILES[t]
            cut = np.s_[y - 20 if y >= 20 else 0:y + 180, x - 20:x + 180]
            row = np.hstack([v[cut] / S.GROUND for v in (planes[S.SHARP[t]], light, mean, truth)])
            cv2.imwrite(str(pictures / f'tile-{t}.png'), np.uint8(np.clip((row[..., ::-1] - .5) / 1., 0, 1) ** (1 / 2.2) * 255))
    print('What must fail:')
    for name, k in {'a noise ten times too low (1 a must fail)': dict(noise=(S.GAIN / 100, S.READ / 10)), 'a noise ten times too high (2 a must fail)': dict(noise=(S.GAIN * 100, S.READ * 10)),
                    'black given 5 steps wrong (1 c must fail)': dict(black=5, white=S.WHITE + 5)}.items():
        for on, light in folds(made(planes, **k)).items():
            one_and_two(f'the {on}, {name}', light, mean)


def line_5(pictures):
    planes = list(S.scene())
    middle = lambda t: (S.TILES[t][0] + 80, S.TILES[t][1] + 80)

    def named(w, order=range(S.N)):
        told = [why(w, *middle(t)).sharpest for t in range(S.N)]
        return sum(t is not None and order[t] == S.SHARP[k] for k, t in enumerate(told))
    w = made(planes)
    n = named(w)
    even = [why(w, x, 880).sharpest for x in range(100, 1400, 230)]
    print(f'LINE 5. why names the sharp plane at {n} of {S.N} tiles; on even ground, at {len(even)} places, it names {even}. {ok(n == S.N and len(even) == 6 and not any(v is not None for v in even))}')
    for t in range(S.N, len(S.TILES)):
        print(f'    detail in {S.COLOURS[t]} alone, sharp in {S.SHARP[t]}: why names {why(w, *middle(t)).sharpest}')
    lot = np.random.default_rng(3).permutation(S.N)
    n = named(made([planes[k] for k in lot]))
    print(f'    must fail, the planes in an order by lot: {n} of {S.N}, 6 or fewer: {ok(n <= 6)}')
    n = named(made([np.uint16(np.rint(p + 512)) for p in planes], white=S.WHITE + 512, black=512))
    print(f'    the same planes as whole numbers of 16 bits: {n} of {S.N} {ok(n == S.N)}')


def line_10(pictures):
    from bench import arrays as A
    lot = np.random.default_rng(10)
    steps = 200, 800, 1500, 4000, 8000
    light = np.repeat(np.repeat(np.float32(steps)[None], 300, 0), 300, 1)[..., None] * np.float32([.6, 1, .8])
    lines, share, *_ = A.measured(S.noisy(light, lot), S.noisy(light, lot))
    got = np.array([[(a + b * v * f) / (S.GAIN * v * f + S.READ ** 2) for v in steps] for (a, b), f in zip(lines, (.6, 1, .8))])
    print(f'LINE 10 a. The variance found over the true one, at {steps}, for red, green, blue:\n{got.round(3)} {ok(((got >= .93) & (got <= 1.07)).all())}')
    m = made_stack()
    w = window(window(m.stack, at=m.places['pit'], size=200, store=m.store).folder, turn=0).wide
    a = w.about
    v = stack_from(w.planes, white=a['white'] - a['black'], variance=[q[::2, ::2] for q in w.variance], share=w.noise, pieces=a['per_chunk'])
    BOTH[v.folder] = v
    print('The plant: the limits found over those that the engine measured, size by size (a finding where one that was measured lies outside of .9 to 1.1)')
    for k, (its, theirs) in enumerate(zip(v.about['thresholds'], a['thresholds'])):
        print(f'    size {k}, ' + ('measured' if its['measured'] else 'reckoned') + ': ' + '; '.join(f'{n} {np.divide(its[n], theirs[n]).round(3)}' for n in ('dominance', 'coherence', 'wide')))
    planes = list(S.scene(smoothed=.8))
    mean = S.average(planes)
    pair = [S.noisy(S.clean(12), np.random.default_rng([99, k]), .8) for k in (0, 1)]
    own = np.median(S.slopes(planes[S.SHARP[0]], [0])[0])
    print(f'LINE 10 b. Noise smoothed by .8 px. (The sharp plane itself holds {own:.3f}.)')
    w = made(planes, noise=None, twice=pair)
    print(w)
    for on, light in folds(w).items():
        one_and_two(f'the {on}, noise measured from the pair', light, mean)
    lines = A.measured(*pair)[0]
    var = lambda k: lines[1][0] + lines[1][1] * np.maximum(planes[k][..., 1], 0)
    for on, light in folds(made(planes, noise=None, variance=var)).items():
        one_and_two(f'the {on}, must fail 1 a or 1 b: the variance right, its share left white', light, mean)


def line_11(pictures):
    rows = S.rows()
    planes = [S.moved(k, rows[k], np.random.default_rng([11, k])) for k in range(S.N)]
    w = made(planes, placement=rows)
    mean = S.average(w.planes)
    print(f'LINE 11. {w.about["not_a_cameras"]["placed"]}.')
    truth = S.clean(None, edge=True)
    edge = {'the bottom 12 rows': np.s_[-12:, 200:-12], 'the right 12 columns below': np.s_[780:, -12:]}
    lights = folds(w)
    keep = S.STRIP
    S.STRIP = np.s_[780:980, 180:-12]                                    # away from the tile that lies across the edge
    for on, light in lights.items():
        one_and_two(f'the {on}, laid by the placement', light, mean, low=(.85, .80))
        for name, cut in edge.items():
            g = S.ground(light, mean, cut)
            print(f'    {name}: the mean off by {g[:, 2].round(2)} errors {ok((abs(g[:, 2]) <= 3).all())}; told: 1 a {g[:, 0].round(3)}, 1 b {g[:, 1].round(3)}')
    light = lights['card']
    y0, y1, x0, x1 = (int(v) for v in __import__('re').search(r'\[(\d+):(\d+), (\d+):(\d+)\]', w.about['not_a_cameras']['placed']).groups())
    rim, within = (light - truth)[800:960, :x0], (light - truth)[800:960, x0:60]
    print(f'    the tile across the left edge: off the truth by {rim.std((0, 1)).round(1)} in the {x0} columns that not all planes reach, {within.std((0, 1)).round(1)} beside them; '
          f'the sharp plane is off by {(w.planes[12] - truth)[800:960, x0:60].std((0, 1)).round(1)} there')
    if pictures:
        row = np.hstack([v[780:980, :200] / S.GROUND for v in (light, mean, truth)])
        cv2.imwrite(str(pictures / 'across-the-edge.png'), np.uint8(np.clip((row[..., ::-1] - .5) / 1., 0, 1) ** (1 / 2.2) * 255))
    print('What must fail:')
    nought = np.zeros_like(light)
    reach = [cv2.warpAffine(np.ones((S.H, S.W), np.float32), np.float32([[1 / g, 0, 699.5 - 699.5 / g - dx / g], [0, 1 / g, 499.5 - 499.5 / g - dy / g]]), (S.W, S.H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
             for g, dx, dy in rows]
    nought = S.average(p * r[..., None] for p, r in zip(w.planes, reach))
    for name, cut in edge.items():
        g = S.ground(nought, mean, cut)
        print(f'    pixels beyond a plane taken as nought, {name}: off by {g[:, 2].round(1)} errors: {ok((abs(g[:, 2]) > 3).all())}')
    for name, k in {'without the placement': None, 'its sign turned': [(2 - g, -dx, -dy) for g, dx, dy in rows]}.items():
        for on, light in folds(made(planes, placement=k)).items():
            one_and_two(f'the {on}, {name} (2 must fail)', light, mean, low=(.85, .80))
    S.STRIP = keep


def line_12(pictures):
    planes = list(S.scene())
    mean = S.average(planes)
    w = made(planes)
    P = stack(w.folder)
    light = np.asarray(P.light)
    row = light[S.STRIP].mean((0, 1))
    off = [row[c] / row[1] / (S.GROUND[c] / S.GROUND[1]) - 1 for c in (0, 2)]
    print(f'LINE 12 a. In the master, red over green is off by {off[0]:+.4f}, blue over green by {off[1]:+.4f} {ok(max(map(abs, off)) <= .01)}; must fail, red and blue changed over: {ok(abs(row[2] / row[1] / (800 / 1500) - 1) > .01)}')
    one_and_two('LINE 12 b. The master', light * S.WHITE, mean)
    a = finish(w)
    print(f'    what finish gives is the master, value for value: {ok(np.array_equal(a.light, light))}')
    step = np.spacing(np.float32(1))
    whole = w.whole / np.float32(S.WHITE)
    off = abs(light - whole).max((0, 1))
    print(f'LINE 12 c. The master less the merge over white, the most, for each colour: {off}; one step of its numbers at 1 is {step:.2g}. {ok((off <= step).all())}')
    m = made_stack()
    c = window(m.stack, at=m.places['pit'], size=200, store=m.store)
    both = finish(c), finish(c, without='restoration')
    print(f'    must fail, a finish with the restoration on (the made beetle, for this stack has no figures of one): off by {abs(both[0].light - both[1].light).max():.4f}')
    print('LINE 12 d. Six planes, then seven.')
    six, seven = made(planes[:6]), made(planes[:7])
    for name, f in {'finish': lambda: finish(six), 'finish with a light': lambda: finish(six, light=six.whole), 'stack': lambda: stack(six.folder)}.items():
        try:
            f()
            print(f'    {name}: TAKEN')
        except Exception as why_not:
            print(f'    {name}: {type(why_not).__name__}: {why_not}')
    print(f'    seven: {stack(seven.folder).size}')
    some = [t for t in range(S.N) if S.SHARP[t] < 6]
    for on, light in folds(six).items():
        one_and_two(f'LINE 12 e. Six planes on the {on}, {len(some)} tiles', light, S.average(planes[:6]), some, told=True)


def bias(pictures):
    """No line: why line 1 c is not met in green. The merge less the plain average on even ground, with the variance of each pixel taken from its own light, as the engine
    does, and with the same variance everywhere, that of the true light."""
    even = S.GAIN * S.GROUND[1] + S.READ ** 2
    print('WHY 1 c. Merge less average on the strip, steps, red green blue; in brackets the spread of that mean, from 40 squares')
    for seed in (1, 2, 3):
        planes = list(S.scene(seed))
        mean = S.average(planes)
        for name, k in {'its own light': {}, 'the true light': dict(noise=float(even ** .5))}.items():
            off = (fold(made(planes, **k)).light - mean)[S.STRIP]
            parts = np.array([[q.mean((0, 1)) for q in np.array_split(p, 10, 1)] for p in np.array_split(off, 4, 0)]).reshape(-1, 3)
            print(f'    seed {seed}, the variance from {name}: ' + ' '.join(f'{m:+.4f} ({s:.4f})' for m, s in zip(parts.mean(0), parts.std(0) / 40 ** .5)), flush=True)


def main(args):
    pictures = None
    if '--pictures' in args:
        at = args.index('--pictures')
        pictures, args = pathlib.Path(args[at + 1]), args[:at] + args[at + 2:]
        pictures.mkdir(exist_ok=True)
    all_ = {'1': lines_1_2, '5': line_5, '10': line_10, '11': line_11, '12': line_12, 'bias': bias}
    try:
        for line in args or list(all_)[:-1]:
            all_[line](pictures)
    finally:
        for folder in BOTH:
            if folder.name.startswith('arrays-'):
                shutil.rmtree(folder, ignore_errors=True)


if __name__ == '__main__':
    main(sys.argv[1:])
