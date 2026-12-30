"""Cells whose "sharp shot" is a blurred glint: its disc has fine rings, neighbouring shots share them, and the measure takes them for drawing. A rule takes such cells out of a SECOND count of the six lines.

Run: python -B rings.py made
     python -B rings.py tops <folder of the window> <new file>
     python -B rings.py trial <beetle.npz> <folder of the window> <fold without> <fold with> <cost.py's reading> <file of tops>

THE RULE, the reader's (reviews/lines-read.md, tenth section, C), written down before any count on the scarab or the dragonfly was opened:
"a cell is out if within 32 px something over .3 of full scale stands twice as high in a shot 5 planes or more away as in the cell's own".
My readings: how high: the highest px of any colour after a blur of 1 px, so that a single struck px is no glint, in the cell and the two cells round it on every side. The cell's own shot is the sharp one by green.
MADE, two proofs before it is tried on anything: a glint that is a ringed disc in the planes away from its own must be found, in every cell that the measure calls strong and sharp 5 planes or more from the glint, and
there must be such cells; honest fine drawing must be left whole, by itself and with a glint of its own depth beside it. Told, no limit: honest drawing beside a glint of another depth goes out too. That is its price.
TRIAL on the beetle: it must take out most of the 216 suspects (10 L* or more off in both merges) and at most 1 in 10 of the other cells in place. Else it is not used.
THE 62 PLACES of the suspects, by number: the thing within 32 px of the farthest cell stands twice as high in a shot 5 planes or more away as in the cell's own, and both merges hold half that height or more. Those that
fail are named, to be looked at.
THE FIRST COUNT JUDGES. If the second gives another verdict, both are said in one sentence and the word is "not settled"."""
import pathlib
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'scripts')]
import measure as m

AWAY, TIMES, LEAST = 5, 2., .3


def highest(p):
    """For each cell the highest px of any colour, in it and in the two cells round it."""
    v = m.blur(np.ascontiguousarray(p, np.float32), 1.).max(2)
    h, w = (n // m.CELL for n in v.shape)
    v = v[:h * m.CELL, :w * m.CELL].reshape(h, m.CELL, w, m.CELL).max((1, 3))
    return cv2.dilate(v, np.ones((5, 5), np.uint8))


def elsewhere(high, sharp):
    """(the height in the cell's own shot, the greatest height 5 planes or more away, in which plane)."""
    k = np.arange(len(high))[:, None, None]
    far = np.where(np.abs(k - sharp) >= AWAY, high, -1)
    return np.take_along_axis(high, sharp[None], 0)[0], far.max(0), far.argmax(0)


def ringed(high, sharp):
    own, other, _ = elsewhere(high, sharp)
    return (other > LEAST * m.FULL) & (other >= TIMES * own)


def tops(folder, to):
    from bench import Window
    assert not pathlib.Path(to).exists(), 'the file is there'
    w = Window(folder).wide
    np.savez(to, high=np.stack([highest(w.planes[k]) for k in range(len(w.numbers))]))


def trial(count, folder, without, with_rule, read, file):
    from bench import Window
    import broad
    import cost
    import lead
    w, d = Window(folder).wide, cost.given(count, read, cost.CUT)
    with np.load(count) as z:
        sharp = z['sharp'][..., 1].astype(int)
    with np.load(file) as z:
        high = z['high']
    out, base, shot = ringed(high, sharp), d['place'] & d['inner'] & d['asked'], broad.looks(d['broad'][..., 1])
    merges = cost.folds(w, (without, with_rule))
    off, on = (cost.Merge(v, d) for v in merges)
    held = [highest(v) for v in merges]
    away = [np.abs(broad.looks(v.broad[..., 1]) - shot) for v in (off, on)]
    odd = base & (away[0] >= 10) & (away[1] >= 10)
    a, b = int((odd & out).sum()), int((base & ~odd & out).sum())
    n, rest = int(odd.sum()), int((base & ~odd).sum())
    print(f'THE TRIAL: of {n} suspects {a} are out ({a / n:.1%}), of the {rest} others in place {b} ({b / rest:.1%})')
    good = a > n / 2 and b <= rest / 10
    print('   ' + ('THE RULE IS USED' if good else 'THE RULE IS NOT USED'))
    own, other, plane = elsewhere(high, sharp)
    many, which = cv2.connectedComponents(np.uint8(odd), connectivity=8)
    x0, y0 = w.where(0, 0)
    fail = []
    for q in range(1, many):
        cells = np.argwhere(which == q)
        i, j = cells[away[1][tuple(cells.T)].argmax()]
        if not (other[i, j] >= TIMES * own[i, j] and min(h[i, j] for h in held) >= other[i, j] / 2):
            fail.append(f'   at {16 * j + 8},{16 * i + 8} (in the picture {x0 + 16 * j + 8},{y0 + 16 * i + 8}), {len(cells)} cells, shot {sharp[i, j]}: {own[i, j]:.0f} steps in it, {other[i, j]:.0f} in shot {plane[i, j]}, in the merges {held[0][i, j]:.0f} and {held[1][i, j]:.0f}')
    print(f'\nTHE PLACES OF THE SUSPECTS: {many - 1}; a thing twice as high elsewhere that both merges hold at half or more: {many - 1 - len(fail)}; fail: {len(fail)}')
    print('\n'.join(fail))
    print('\nTHE SHARES of green detail that are lost, cells in place, without the rule and with it')
    for name, low, top in (('t 4 to 16', 4, 16), ('t 16 and more', 16, np.inf)):
        for also, p in (('all', base), ('without the ringed', base & ~out), ('the ringed alone', base & out)):
            p = p & (d['best'] >= low) & (d['best'] < top)
            lost = [1 - float((v.kept * d['have'])[p].sum() / max(d['have'][p].sum(), 1e-9)) for v in (off, on)]
            print(f'   {name:14} {also:20} {p.sum():6} cells: {lost[0]:.1%} and {lost[1]:.1%}; the same by the middle cell {1 - np.median(off.kept[p]):.1%} and {1 - np.median(on.kept[p]):.1%}' if p.any() else f'   {name:14} {also:20}      0 cells')
    print('\nTHE OTHER SHARE (pair.py): strong green in place that loses .33 L* or more in the chosen picture, without the rule and with it')
    for also, p in (('all', base), ('without the ringed', base & ~out), ('the ringed alone', base & out)):
        p, seen = p & (d['best'] >= 16), []
        for v in (off, on):
            gone = (1 - v.kept) * np.sqrt(np.maximum(d['best'], 0)) * lead.BAND * np.sqrt(lead.DARK + lead.SLOPE * d['light'])
            seen.append(float((lead.chosen(d['light'], gone)[p] >= lead.SEEN_L).mean()))
        print(f'   {also:20} {p.sum():6} cells: {seen[0]:.2%} and {seen[1]:.2%}')


def made():
    """Twenty-five drawn planes of 192 px, with a placed plane's noise."""
    many, side, dark, slope = 25, 192, 1.78, .404
    yy, xx = np.mgrid[:side, :side].astype(np.float32)

    def glint(k, home, x, y):
        """A light of .8 of full scale and 3 px; away from its plane a disc of the same energy with rings of 5 px and a bright rim."""
        r = 3 + 2.5 * abs(k - home)
        rho = np.hypot(xx - x, yy - y)
        rings = 1 + .5 * np.cos(2 * np.pi * (r - rho) / 5) if k != home else 1
        return .8 * m.FULL * (3 / r) ** 2 * np.clip(r - rho + .5, 0, 1) * rings

    def drawing(k, home, light):
        lot = np.random.default_rng(3)
        v = m.fine(lot.standard_normal((side, side), np.float32))
        v = light * (1 + .2 * v / v.std())
        return m.blur(np.maximum(v, 0), .5 * abs(k - home)) if k != home else np.maximum(v, 0)

    def read(scene):
        lot = np.random.default_rng(5)
        planes = []
        for k in range(many):
            v = np.repeat(scene(k)[..., None], 3, 2)
            planes.append(np.float32(v + np.sqrt(dark + slope * v) * np.dstack([m.GRAIN[0][q] * m.grainy(lot, v.shape[:2]) for q in range(3)])))
        f = [m.fine(m.steady(p[..., 1], dark, slope)) for p in planes]
        unit = float((m.GRAIN[0][1] * m.fine(m.grainy(lot, (1024, 1024)))).var())
        t = np.stack([m.cells(a * b) for a, b in zip(f, f[1:])]) / unit
        own = np.stack([m.cells(a * a) for a in f])
        pair = t.argmax(0)
        sharp = np.where(np.take_along_axis(own, pair[None], 0)[0] >= np.take_along_axis(own, pair[None] + 1, 0)[0], pair, pair + 1)
        return t.max(0), sharp, ringed(np.stack([highest(p) for p in planes]), sharp)

    ok = True
    for name, scene, home in (('a ringed glint, sharp in plane 18, over plain ground', lambda k: 40 + glint(k, 18, 96, 96), 18),):
        t, sharp, out = read(scene)
        fooled = (t >= 16) & (np.abs(sharp - home) >= AWAY)
        ok &= bool(fooled.any() and out[fooled].all())
        print(f'{name}: {(t >= 16).sum()} cells with t of 16 and more, {fooled.sum()} of them called sharp {AWAY} planes or more from it, median t {np.median(t[fooled]) if fooled.any() else 0:.0f}; found {(out & fooled).sum()}')
    for name, scene, free in (('honest fine drawing, sharp in plane 8', lambda k: drawing(k, 8, 300.), True), ('the same with a glint of its own depth in it', lambda k: drawing(k, 8, 300.) + glint(k, 8, 96, 96), True),
                              ('the same with a glint of plane 18 in it: the price', lambda k: drawing(k, 8, 300.) + glint(k, 18, 96, 96), False)):
        t, sharp, out = read(scene)
        p = (t >= 16) & (np.abs(sharp - 8) <= 1)
        if free:
            ok &= bool(p.sum() >= 100 and not out[p].any())
        print(f'{name}: {p.sum()} cells with t of 16 and more, sharp there; taken out {(out & p).sum()}')
    print('MADE: both proofs hold' if ok else 'MADE: A PROOF FAILS, the rule is not used')
    sys.exit(0 if ok else 3)


if __name__ == '__main__':
    dict(made=made, tops=tops, trial=trial)[sys.argv[1]](*sys.argv[2:])
