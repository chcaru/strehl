"""What the haze rule may cost: six counts on the kept pair of folds of the clean beetle window, the rule off and on. Nothing is folded.

Run: python -B cost.py <beetle.npz> <folder of the window> <fold without the rule> <fold with it> <scratch file for the reading of the planes>

THE LIMITS, by the reader (reviews/lines-read.md, sixth section, B), in place before any of it was counted:
1. A second shot. Every strong cell is held to the OTHER shot of its sharp pair, over what the two share. The rule's gain in `kept`, from 16 up, is at least .7 of what the first shot gave.
2. Grain. In cells with no colour at 4, those within 32 px of drawing apart from the rest, and light under and over 100 steps apart: the energy of each colour in the fine band and in a coarse one (a blur
   of 4 px less one of 16), on over off. At most 1.21 in energy at the median and at the 99th of 100.
3. What gets worse. Cells in place from `t` 8 up, by `kept`: better by .1 or more, worse by .1 or more. Worse is at most 1 in 100 of those asked, and at most 1 in 4 of the better. 16 and more decides.
4. Faint texture beside a strong glint. Cells within 32 px of light over .70 of full scale, `t` of 8 or more, own light of 100 steps or more, detail under 4 in 100 of that light: worse by .1 in at most
   1 in 100, and no more often than better. Under 100 such cells: no verdict.
5. Small lights. Points that stand in both shots of the pair at twice the light round them: halved by the rule in at most 1 in 1,000, and fewer than it brings back.
6. Broad light. The light of a cell, blurred by 8 px, is off the sharp shot's by 10 in 100 or more with the rule and not without: at most 1 in 1,000 cells in place.
Must fail, and are asked first: the fold without the rule with a tenth of a shot's noise energy added fails 2; the fold with the rule blurred by 1.2 px fails 3. If either passes, nothing more is told.

MY READINGS of what the words leave open, fixed before the run as well:
- All: green and its pair, unless a colour is named; only cells that lie a cell or more inside the folds. "In place" as in lead.py.
- 2: "at the median and at the 99th" is the quantile of the cells' energies with the rule over the same quantile without it. The quantiles of each cell's own ratio are told beside it and judge nothing: a ratio
  of two small energies strays by chance. A class of under 100 cells is told and judges nothing. The light is that of the fold without the rule, green.
- 4: the strong light is of either fold, any colour.
- 5: a point is the highest of 3 x 3 px of one colour, twice the mean of a ring round it (11 x 11 px less 5 x 5) and over it by 8 noises of the shot, and in the other shot within 1 px likewise. In a merge its height is
  the highest of 3 x 3 px less that ring. Halved: under half its height without the rule; brought back: the other way round; the greater of the two is a quarter of the shot's height or more. The three colours are added.
- 6: any of the three colours counts; each is told too."""
import json
import pathlib
import pickle
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'scripts')]
import lead
import measure as m

CUT, STEP, MANY = 256, .1, 100
BLOCK = np.ones((3, 3), np.uint8)


def ring(v):
    return (cv2.blur(v, (11, 11)) * 121 - cv2.blur(v, (5, 5)) * 25) / 96


def points(v, noise):
    """Where a small light stands in a shot, and how high: [i, j, colour]."""
    r = ring(v)
    high = v - r
    stands = (v >= 2 * r) & (high > 8 * np.sqrt(np.maximum(noise[0] + noise[1] * np.maximum(v, 0), 0)))
    return stands & (v == cv2.dilate(v, BLOCK)), cv2.dilate(np.uint8(stands), BLOCK) > 0, high


def reading(file, folder, to):
    """One pass over the planes: the other shot's fine green, both shots' small lights and the sharp shot's broad light, each in the cells whose shot it is."""
    from bench import Window
    w = Window(folder).wide
    with np.load(pathlib.Path(file).with_suffix('.drawing.npz')) as z:
        t, noise, ref = z['t'][..., 1], tuple(float(v) for v in z['noise']), z['ref'][..., 1].astype(np.float32)
    pair = t.argmax(0)
    with np.load(file) as z:
        sharp = z['sharp'][..., 1].astype(int)
    other = 2 * pair + 1 - sharp
    assert (np.abs(sharp - other) == 1).all() and (np.minimum(sharp, other) == pair).all()
    shape = ref.shape
    out = dict(other=np.zeros(shape, np.float32), top=np.zeros((*shape, 3), bool), also=np.zeros((*shape, 3), bool), high=np.zeros((*shape, 3), np.float32), broad=np.zeros((*sharp.shape, 3), np.float32))
    worst = 0.
    for k in range(len(w.numbers)):
        a, b = sharp == k, other == k
        if not (a.any() or b.any()):
            continue
        p = np.ascontiguousarray(w.planes[k], np.float32)
        f = m.fine(m.steady(np.ascontiguousarray(p[..., 1]), *noise))
        stands, near, high = points(p, noise)
        at, by = (np.zeros(shape, bool) for _ in range(2))
        for q, c in ((at, a), (by, b)):
            big = m.spread(c)
            q[:big.shape[0], :big.shape[1]] = big
        out['other'][by] = f[by]
        out['top'][at], out['high'][at], out['also'][by] = stands[at], high[at], near[by]
        out['broad'][a] = m.cells(m.blur(p, 8.))[a]
        worst = max(worst, float(np.abs(f[at] - ref[at]).max()) if a.any() else 0)
    print(f'the sharp shot read again parts from the saved one by {worst:.2g} at most')
    np.savez(to, noise=noise, **out)


class Merge:
    """A merge asked for all six."""

    def __init__(self, light, d):
        self.light, bent = light, m.steady(light, *d['noise'])
        self.set(bent, d)
        self.high = cv2.dilate(light, BLOCK) - ring(light)
        self.broad = m.cells(m.blur(light, 8.))

    def set(self, bent, d):
        f = m.fine(bent)
        self.kept = m.cells(f[..., 1] * d['ref']) / d['unit'] / d['have']
        self.second = m.cells(f[..., 1] * d['other']) / d['unit'] / np.maximum(d['best'], .5)
        self.fine, self.coarse = m.cells(f * f), m.cells((m.blur(bent, 4.) - m.blur(bent, 16.)) ** 2)


def near(where, cells):
    return cv2.dilate(np.uint8(where), np.ones((2 * cells + 1,) * 2, np.uint8)) > 0


def grain(off, on, d, say=True):
    """Line 2: the worst quotient of a class that judges."""
    flat = (d['all'] < 4).all(2) & d['inner']
    close, dark, worst = near(~(d['all'] < 4).all(2), 2), m.cells(off.light[..., 1]) < 100, 0.
    for name, here in (('near drawing, dark', close & dark), ('near drawing, lit', close & ~dark), ('away, dark', ~close & dark), ('away, lit', ~close & ~dark)):
        here = here & flat
        n = int(here.sum())
        if say:
            print(f'   {name}: {n} cells' + ('' if n >= MANY else ', judges nothing'))
        if n < 2:
            continue
        for band in ('fine', 'coarse'):
            a, b = getattr(off, band)[here], getattr(on, band)[here]
            of = np.percentile(b, (50, 99), axis=0) / np.percentile(a, (50, 99), axis=0)
            own = np.percentile(b / np.maximum(a, 1e-9), (50, 99), axis=0)
            worst = max(worst, float(of.max())) if n >= MANY else worst
            if say:
                print(f'      {band:6} red, green, blue: at the median {of[0].round(2).tolist()}, at the 99th {of[1].round(2).tolist()}; each cell\'s own, beside it: {own[0].round(2).tolist()}, {own[1].round(2).tolist()}')
    return worst


def worse(off, on, here):
    """(asked, better, worse) by STEP of `kept`."""
    more = (on.kept - off.kept)[here]
    return int(here.sum()), int((more >= STEP).sum()), int((more <= -STEP).sum())


def third(off, on, d, say=True):
    base = d['place'] & d['inner'] & d['asked']
    told = {name: worse(off, on, base & a) for name, a in (('8 to 16', (d['best'] >= 8) & (d['best'] < 16)), ('16 and more', d['best'] >= 16))}
    if say:
        for name, (n, up, down) in told.items():
            print(f'   t {name}: {n} cells, better {up} ({up / n:.2%}), worse {down} ({down / n:.2%})')
    n, up, down = told['16 and more']
    return down <= .01 * n and down <= up / 4


def given(file, to, cut):
    """What the count and the reading saved, by cells and by px. `cut`: px that the merges lack at each edge."""
    a = lead.faint(file)
    with np.load(to) as z:
        d = {k: z[k] for k in z.files}
    with np.load(pathlib.Path(file).with_suffix('.drawing.npz')) as z:
        d |= dict(ref=z['ref'][..., 1].astype(np.float32), unit=float(z['plain'][1]))
    with np.load(file) as z:
        d['all'] = z['best'][..., :3]
    d |= dict(have=a['have'], best=a['best'], place=a['place'] == 0, asked=a['asked'], light=a['light'], inner=np.zeros(a['best'].shape, bool))
    c = cut // m.CELL + 1
    d['inner'][c:-c, c:-c] = True
    d['noise'] = tuple(float(v) for v in d['noise'])
    return d


def folds(w, files):
    """Kept folds of a window, laid into its own merge at the edge that they lack."""
    out = [np.array(w.whole, np.float32, order='C') for _ in files]
    for v, f in zip(out, files):
        v[CUT:-CUT, CUT:-CUT] = np.asarray(pickle.loads(pathlib.Path(f).read_bytes())['light'], np.float32)
    return out


def main(file, folder, without, with_rule, to):
    if not pathlib.Path(to).is_file():
        reading(file, folder, to)
    from bench import Window
    w, d = Window(folder).wide, given(file, to, CUT)
    off, on = (Merge(v, d) for v in folds(w, (without, with_rule)))
    lines_of(off, on, d, w, to)


def lines_of(off, on, d, w, to):
    """The two inputs that must fail, the six lines, and what is told beside them."""
    print('MUST FAIL')
    lot = np.random.default_rng(29)
    bent = m.steady(off.light, *d['noise'])
    bent += np.sqrt(np.float32(.1)) * np.dstack([m.GRAIN[0][q] * m.grainy(lot, bent.shape[:2]) for q in range(3)])
    noisy = Merge.__new__(Merge)
    noisy.set(bent, d)
    soft = Merge(m.blur(on.light, 1.2), d)
    q, ok = grain(off, noisy, d, False), third(off, soft, d, False)
    print(f'   without the rule, a tenth of a shot\'s noise energy added: line 2 reads {q:.2f}, {"it fails, as it must" if q > 1.21 else "IT PASSES"}')
    print(f'   with the rule, blurred by 1.2 px: line 3, {worse(off, soft, d["place"] & d["inner"] & d["asked"] & (d["best"] >= 16))}: {"IT PASSES" if ok else "it fails, as it must"}')
    if q <= 1.21 or ok:
        raise SystemExit('an input that must fail passes: nothing more is told')
    del noisy, soft, bent

    lines = {}
    base = d['place'] & d['inner'] & d['asked']
    strong = base & (d['best'] >= 16)
    print('\n1. A SECOND SHOT')
    first = float(((on.kept - off.kept) * d['have'])[strong].sum() / d['have'][strong].sum())
    other = float(((on.second - off.second) * d['best'])[strong].sum() / d['best'][strong].sum())
    print(f'   {strong.sum()} cells; the gain by the sharp shot {first:.4f}, by the other shot {other:.4f}: {other / first:.2f} of it')
    lines['1. a second shot: .7 or more'] = other / first, other / first >= .7
    print('\n2. GRAIN')
    q = grain(off, on, d)
    lines['2. grain: 1.21 at most'] = q, q <= 1.21
    print('\n3. WHAT GETS WORSE')
    ok = third(off, on, d)
    n, up, down = worse(off, on, strong)
    print(f'   kept over 1.1, 16 and more: {(off.kept[strong] > 1.1).sum()} without the rule, {(on.kept[strong] > 1.1).sum()} with it')
    lines['3. worse: 1 in 100 at most, and a quarter of the better'] = (down / n, down / max(up, 1)), ok
    print('\n4. FAINT TEXTURE BESIDE A STRONG GLINT')
    hot = np.maximum(off.light.max(2), on.light.max(2)) > m.BRIGHT * m.FULL
    close = m.cells(cv2.dilate(np.float32(hot), np.ones((65, 65), np.uint8))) > 0
    detail = 100 * np.sqrt(np.maximum(d['best'], 0)) * lead.BAND * np.sqrt(lead.DARK + lead.SLOPE * d['light']) / d['light']
    here = base & close & (d['best'] >= 8) & (d['light'] >= 100) & (detail < 4)
    n, up, down = worse(off, on, here)
    print(f'   {n} cells (of {int((base & close).sum())} in place beside such light), better {up}, worse {down}')
    lines['4. faint texture beside a glint: 1 in 100 at most, and no more than better'] = (n, up, down), None if n < MANY else down <= .01 * n and down <= up
    print('\n5. SMALL LIGHTS')
    size = [16 * v for v in d['best'].shape]
    inside = m.spread(d['place'] & d['inner'])[..., None]
    s = np.s_[:size[0], :size[1]]
    stand = d['top'][s] & d['also'][s] & inside
    h0, h1, its = off.high[s], on.high[s], d['high'][s]
    seen = stand & (np.maximum(h0, h1) >= its / 4)
    less, more = seen & (h1 < h0 / 2), seen & (h0 < h1 / 2)
    n = int(stand.sum())
    for q, name in enumerate(('red', 'green', 'blue')):
        print(f'   {name}: {stand[..., q].sum()} points, halved {less[..., q].sum()}, brought back {more[..., q].sum()}')
    print(f'   all: {n} points, {int(seen.sum())} of them in a merge at a quarter or more; halved {less.sum()} ({less.sum() / max(n, 1):.3%}), brought back {more.sum()}')
    lines['5. small lights halved: 1 in 1,000 at most, and fewer than brought back'] = (int(less.sum()), n, int(more.sum())), less.sum() <= .001 * n and less.sum() < more.sum()
    print('\n6. BROAD LIGHT')
    a, b = (np.abs(v.broad / np.maximum(d['broad'], 1e-3) - 1) >= .1 for v in (off, on))
    new, gone, n = (b & ~a)[base], (a & ~b)[base], int(base.sum())
    print(f'   {n} cells in place; off by 10 in 100 or more without the rule {a[base].sum(0).tolist()}, with it {b[base].sum(0).tolist()}; only with it {new.sum(0).tolist()}, only without it {gone.sum(0).tolist()}')
    print(f'   any colour: only with it {new.any(1).sum()} ({new.any(1).sum() / n:.3%}), only without it {gone.any(1).sum()}')
    lines['6. broad light off by the rule alone: 1 in 1,000 at most'] = (int(new.any(1).sum()), n), new.any(1).sum() <= .001 * n
    print('\nTHE SIX')
    for name, (what, ok) in lines.items():
        print(f'   {name}: {np.round(what, 4).tolist()}: {"no verdict" if ok is None else "holds" if ok else "MISSED"}')
    x0, y0 = w.where(0, 0)
    more = on.kept - off.kept
    order = sorted(np.argwhere(strong & (more <= -STEP)).tolist(), key=lambda q: more[tuple(q)])
    pathlib.Path(to).with_suffix('.worst.json').write_text(json.dumps([dict(at=[int(x0 + 16 * j + 8), int(y0 + 16 * i + 8)], t=float(d['best'][i, j]), light=float(d['light'][i, j]), kept=[float(off.kept[i, j]), float(on.kept[i, j])]) for i, j in order[:60]], indent=1) + '\n', 'utf-8')
    beside(off, on, d, base, b & ~a)
    return lines


def beside(off, on, d, base, by_rule):
    print('\nBESIDE IT, to say what lines 2 and 6 are made of. For the beetle it was asked after the six were read. It changes no word above')
    e0, e1 = (v.broad / np.maximum(d['broad'], 1e-3) - 1 for v in (off, on))
    here = by_rule.any(2) & base
    q = np.where(by_rule, np.abs(e1), 0).argmax(2)[..., None]
    a, b, light = (np.take_along_axis(v, q, 2)[..., 0][here] for v in (e0, e1, d['broad']))
    print(f'   6: the {here.sum()} cells, the colour that is most off: from the sharp shot by, in 100, at 10, 50, 90 of 100 cells: without the rule {(100 * np.percentile(np.abs(a), (10, 50, 90))).round(1).tolist()}, with it {(100 * np.percentile(np.abs(b), (10, 50, 90))).round(1).tolist()};'
          f' brighter than the shot with it {(b > 0).sum()}, darker {(b < 0).sum()}')
    print(f'      by over 15 in 100 with it {(np.abs(b) >= .15).sum()}, over 25 {(np.abs(b) >= .25).sum()}; light in steps {np.percentile(light, (10, 50, 90)).round(0).tolist()}; it moved by under 2 in 100 of the light in {(np.abs(b - a) < .02).sum()}')
    n, _, _, _ = cv2.connectedComponentsWithStats(np.uint8(here), connectivity=8)
    print(f'      they lie in {n - 1} places')
    dl = [np.abs(v[base]).max(1) for v in (e0, e1)]
    for step in (.05, .1, .2, .5):
        print(f'      all {base.sum()} cells in place, off by {step:.0%} or more in a colour: {(dl[0] >= step).sum()} without the rule, {(dl[1] >= step).sum()} with it; only with it {((dl[1] >= step) & (dl[0] < step)).sum()}')
    flat = (d['all'] < 4).all(2) & d['inner']
    dark = m.cells(off.light[..., 1]) < 100
    here = flat & dark & near(~(d['all'] < 4).all(2), 2)
    x, y, lot = off.coarse[here], on.coarse[here], np.random.default_rng(29)
    some = [np.median(y[p], 0) / np.median(x[p], 0) for p in (lot.integers(len(x), size=len(x)) for _ in range(2000))]
    print(f'   2: coarse band, near drawing, dark, {len(x)} cells, at the median: {(np.median(y, 0) / np.median(x, 0)).round(3).tolist()}; drawn again by lot 2,000 times, 5 and 95 of 100: {np.percentile(some, 5, 0).round(2).tolist()}, {np.percentile(some, 95, 0).round(2).tolist()} (cells taken as independent: too narrow)')
    faint = d['all'].max(2)
    for low, high in ((-9, 1), (1, 2), (2, 4)):
        p = here & (faint >= low) & (faint < high)
        if p.sum() > 1:
            print(f'      best t of any colour {low} to {high}: {p.sum()} cells, {(np.median(on.coarse[p], 0) / np.median(off.coarse[p], 0)).round(2).tolist()}')


if __name__ == '__main__':
    main(*sys.argv[1:])
