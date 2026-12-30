"""The two lines that the haze rule missed (cost.py), looked at by number and then by a reader. Nothing is folded, and nothing here judges a line again: 2 and 6 stay missed.

Run: python -B broad.py told <beetle.npz> <folder of the window> <fold without the rule> <fold with it> <reading of cost.py> <scratch file for one more reading> <scratch file for the places>
     python -B broad.py sheet <folder of the window> <fold without> <fold with> <places> <key of the first sheet> <finish> <its master> <new folder for the pages> <new folder for the key>
     python -B broad.py suspects <folder of the window> <fold without> <fold with> <places> <new folder for the pages> <new folder for the key> [<rings-beetle.txt: the places that fail there, all of them>]

What is asked is the reader's (reviews/lines-read.md, seventh section, B, C and D). FIXED BEFORE THE RUN, his words and my readings of them:
TOLD. "Off": the light of a cell, blurred by 8 px, over the sharp shot's less 1; put off: a tenth or more in a colour with the rule and not without it; mended: in a colour without it and not with it, and put off in none.
A place: cells that touch, corners too. Size in cells; brighter or darker by the colour that is most off; the move in L* by green through the two curves of the chosen picture, without its relief; colours: how many of the
three are off by a tenth, light where all three are and to one side, else a tint; near a strong light: within 32 px of light over .70 of full scale in either fold; at a step: within 32 px of two cells side by side, both
asked and in place, whose sharp shots lie 3 planes apart or more. The judge is unfit where the pair's other shot parts from the sharp one by 5 in 100 or more in a colour, in the same broad light.
6b, judging nothing: the colour that is most off, by how much farther it is from the sharp shot with the rule than without: farther by 10 points or more, nearer by 10 points or more, in 100 of the cells in place; and
again without the unfit cells. For the beetle it is asked after line 6 was read.
The coarse band of line 2: in the same cells, what the two shots of the pair share of it, as a product, so that their noise falls out; beside it the merges' energy, and what they share with either shot.
SEEN, asked of all cells in place and not only of the 298: 1 L* or more off with the rule and farther than without it by .5 or more, the judge fit; and its mirror. The suspects: 10 L* or more off in both merges.
THE SHEET, by the reader's eighth section, B, changed before anybody saw a page of the first one. 22 places, 400 px a side: the 8 by lot among the places put off and the 4 by lot among the mended that the first sheet
drew (seed 41), as they were; the 4 worst, now by the distance with the rule less that without, judge fit at that cell; the largest place; 5 by lot among the places whose farthest cell has a fit judge, 1 L* or more
and .5 farther (seed 43). Those 5 lie 400 px from every other where that can be had, else 300, 200, 100, 0; the 4 worst and the largest are taken as they are.
A tile is moved so that it lies inside the folds, and marks at its edge show the place. Files: -1 the two sides at 1 time, -2 at 2 times, -3 with the shot in the middle at 1 time, -4 at 2 times, the shot below.
Sides and order by lot, seed 43. All through the chosen finish, without glint layer and restoration, which a shot cannot have.
The finish mended places of its own by hand, and `through` keeps its light there, which is of the merge WITH the rule: a hard edge could stand on the other side that no merge made. So the finish is taken from a store
of this lane where its list of such px (drawn.npy) is empty, and all three pictures show their own light everywhere. Found on a page of the second sheet, which no reader saw.
ADDED BY THE NINTH SECTION, A. The same counts at a step of depth and away from one, by the same 32 px, and with and without the suspects.
SUSPECTS: is what the shot holds there blurred light of another depth, or a real bright thing that both merges lose? 4 of their places by lot (seed 47), 300 px a side, 300 px from each other. Both merges, sides by lot,
and the shots 10 and 5 planes before the sharp one, itself, and 5 and 10 after. Plain light and no finish: one white for the whole page, the 99.8th of 100 px of the sharp shot, the sRGB curve, three gains for the colours
that make the sharp shot grey at the median. Files: -1 the five shots at 1 time, -2 merge, sharp shot, merge at 2 times, -3 the first three shots at 2 times, -4 the last three. Beside it by number, judging nothing: at the
farthest cell the broad light of each shot, and the brightest px within 32 px after a blur of 1 px. Blurred light grows towards its own depth; a real thing is smallest and brightest at the sharp plane."""
import hashlib
import json
import pathlib
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'scripts')]
import cost
import lead
import measure as m

OFF, UNFIT, STEP, FAR, SEED, SIDE = .1, .05, 3, .1, 41, 400


def coarse(bent):
    return m.blur(bent, 4.) - m.blur(bent, 16.)


def more(file, w, to):
    """One pass over the planes: the other shot's broad light, and the coarse band of both shots, each in its cells."""
    with np.load(pathlib.Path(file).with_suffix('.drawing.npz')) as z:
        pair, noise = z['t'][..., 1].argmax(0), tuple(float(v) for v in z['noise'])
    sharp = np.load(file)['sharp'][..., 1].astype(int)
    other, shape = 2 * pair + 1 - sharp, w.shape
    out = dict(broad2=np.zeros((*sharp.shape, 3), np.float32), one=np.zeros((*shape, 3), np.float32), two=np.zeros((*shape, 3), np.float32))
    for k in range(len(w.numbers)):
        a, b = sharp == k, other == k
        if not (a.any() or b.any()):
            continue
        p = np.ascontiguousarray(w.planes[k], np.float32)
        if b.any():
            out['broad2'][b] = m.cells(m.blur(p, 8.))[b]
        c = coarse(m.steady(p, *noise))
        for name, q in (('one', a), ('two', b)):
            big = m.spread(q)
            at = np.zeros(shape, bool)
            at[:big.shape[0], :big.shape[1]] = big
            out[name][at] = c[at]
    np.savez(to, **out)


def by_colour(v):
    return np.take_along_axis(v, np.abs(v).argmax(2)[..., None], 2)[..., 0]


def looks(light):
    """L* of broad light in the chosen picture."""
    return lead.curve(lead.TONE)(lead.curve(lead.LEVEL)(np.log2(np.maximum(light, 0) + lead.ABOVE)))


def sixth(off, on, d, broad2, base):
    """6b, and what it needs."""
    shot = np.maximum(d['broad'], 1e-3)
    e0, e1 = (v.broad / shot - 1 for v in (off, on))
    unfit = np.abs(broad2 / shot - 1).max(2) >= UNFIT
    farther = np.abs(e1).max(2) - np.abs(e0).max(2)
    print('6b, TOLD AND JUDGING NOTHING')
    for name, p in (('all cells in place', base), ('without those whose two shots part by 5 in 100', base & ~unfit)):
        n = int(p.sum())
        a, b = int((farther[p] >= FAR).sum()), int((farther[p] <= -FAR).sum())
        print(f'   {name}: {n}; farther by 10 points or more {a} ({a / n:.2%}), nearer {b} ({b / n:.2%})')
    return e0, e1, unfit


def at_step(sharp, ok):
    """Cells within 32 px of two side by side whose sharp shots lie STEP planes apart or more."""
    step = np.zeros(ok.shape, bool)
    for ax in (0, 1):
        a, b = (np.s_[:-1], np.s_[1:]) if ax == 0 else (np.s_[:, :-1], np.s_[:, 1:])
        jump = (np.abs(sharp[a] - sharp[b]) >= STEP) & ok[a] & ok[b]
        step[a] |= jump
        step[b] |= jump
    return cost.near(step, 2)


def told(file, folder, without, with_rule, read, to, places):
    from bench import Window
    w = Window(folder).wide
    if not pathlib.Path(to).is_file():
        more(file, w, to)
    d = cost.given(file, read, cost.CUT)
    with np.load(to) as z:
        broad2, one, two = (z[k] for k in ('broad2', 'one', 'two'))
    off, on = (cost.Merge(v, d) for v in cost.folds(w, (without, with_rule)))
    base = d['place'] & d['inner'] & d['asked']
    e0, e1, unfit = sixth(off, on, d, broad2, base)
    b0, b1 = np.abs(e0) >= OFF, np.abs(e1) >= OFF
    put = base & (b1 & ~b0).any(2)
    mended = base & (b0 & ~b1).any(2) & ~put
    top = by_colour(e1)
    shot, l0, l1 = (looks(v[..., 1]) for v in (d['broad'], off.broad, on.broad))
    many = b1.sum(2)
    one_way = (many == 3) & (np.abs(np.sign(e1).sum(2)) == 3)
    near_hot = m.cells(cv2.dilate(np.float32(np.maximum(off.light.max(2), on.light.max(2)) > m.BRIGHT * m.FULL), np.ones((65, 65), np.uint8))) > 0
    with np.load(file) as z:
        sharp = z['sharp'][..., 1].astype(int)
    step = at_step(sharp, d['asked'] & d['place'])
    print(f'\nCELLS: {base.sum()} in place, put off {put.sum()}, mended {mended.sum()}; new by the colour that is most off: {((np.abs(e1).max(2) >= OFF) & (np.abs(e0).max(2) < OFF) & base).sum()}')
    for name, p in (('put off', put), ('mended', mended), ('all in place', base)):
        n, move = int(p.sum()), np.abs(l1 - shot)[p]
        side = e1 if name != 'mended' else e0
        print(f'   {name}: {n}; the judge is unfit in {unfit[p].sum()} ({unfit[p].mean():.1%}); near a strong light {near_hot[p].sum()} ({near_hot[p].mean():.1%}), at a step {step[p].sum()} ({step[p].mean():.1%});'
              f' {"brighter" if name != "mended" else "brighter without the rule"} {(by_colour(side)[p] > 0).sum()}')
        print(f'      L* from the shot at 10, 50, 90, 99 of 100 cells: without {np.percentile(np.abs(l0 - shot)[p], (10, 50, 90, 99)).round(2).tolist()}, with {np.percentile(move, (10, 50, 90, 99)).round(2).tolist()}; 1 L* or more: without {(np.abs(l0 - shot)[p] >= 1).sum()}, with {(move >= 1).sum()}')
        if name == 'put off':
            print(f'      colours off by a tenth with the rule: one {(many[p] == 1).sum()}, two {(many[p] == 2).sum()}, three {(many[p] == 3).sum()}, of these to one side {one_way[p].sum()}')
            print(f'      put off, fit and 1 L* or more: {(p & ~unfit & (np.abs(l1 - shot) >= 1)).sum()}; the same and farther than without the rule by .5 L* or more: {(p & ~unfit & (np.abs(l1 - shot) >= 1) & (np.abs(l1 - shot) - np.abs(l0 - shot) >= .5)).sum()}')
    d0, d1 = np.abs(l0 - shot), np.abs(l1 - shot)
    print('\nSEEN, all cells in place, 1 L* or more off and .5 or more farther than in the other merge')
    for name, p in (('the judge fit', base & ~unfit), ('all', base)):
        a, b, n = p & (d1 >= 1) & (d1 - d0 >= .5), p & (d0 >= 1) & (d0 - d1 >= .5), int(p.sum())
        print(f'   {name}: {n} cells; farther with the rule {a.sum()} ({a.sum() / n:.2%}), {(a & put).sum()} of them among those put off; farther without it {b.sum()} ({b.sum() / n:.2%}); by 1 more {(a & (d1 - d0 >= 1)).sum()} and {(b & (d0 - d1 >= 1)).sum()}, by 2 more {(a & (d1 - d0 >= 2)).sum()} and {(b & (d0 - d1 >= 2)).sum()}')
        n, _ = cv2.connectedComponents(np.uint8(a), connectivity=8)
        print(f'      farther with it: {n - 1} places; brighter than the shot {(a & (l1 > shot)).sum()}')
    odd = base & (d0 >= 10) & (d1 >= 10)
    print('   THE SAME BY PLACE, the judge fit; and 1 L* or more off without the rule and with it, all cells')
    for name, p in (('at a step', step), ('away from one', ~step)):
        for also, q in (('', base & p), (', without the suspects', base & p & ~odd)):
            f, n = q & ~unfit, int(q.sum())
            a, b = f & (d1 >= 1) & (d1 - d0 >= .5), f & (d0 >= 1) & (d0 - d1 >= .5)
            places_ = cv2.connectedComponents(np.uint8(a), connectivity=8)[0] - 1
            print(f'      {name}{also}: {f.sum()} fit cells, farther with the rule {a.sum()} ({a.sum() / f.sum():.2%}) in {places_} places, {(a & (l1 > shot)).sum()} brighter, farther without it {b.sum()} ({b.sum() / f.sum():.2%});'
                  f' of {n} cells 1 L* or more off {(q & (d0 >= 1)).sum()} ({(q & (d0 >= 1)).sum() / n:.1%}) and {(q & (d1 >= 1)).sum()} ({(q & (d1 >= 1)).sum() / n:.1%})')
    q = base & ~odd
    print(f'      all cells, without the suspects: {q.sum()}; 1 L* or more off {(q & (d0 >= 1)).sum()} ({(q & (d0 >= 1)).sum() / q.sum():.1%}) and {(q & (d1 >= 1)).sum()} ({(q & (d1 >= 1)).sum() / q.sum():.1%})')
    for name, p in (('at a step', step), ('away from one', ~step)):
        print(f'      line 6 by place, {name}: {(base & p).sum()} cells, put off {(put & p).sum()} ({(put & p).sum() / (base & p).sum():.2%}), mended {(mended & p).sum()} ({(mended & p).sum() / (base & p).sum():.1%})')
    n, _, stat, _ = cv2.connectedComponentsWithStats(np.uint8(odd), connectivity=8)
    print(f'   THE SUSPECTS, 10 L* or more off in both: {odd.sum()} cells in {n - 1} places, the largest {stat[1:, 4].max() if n > 1 else 0}; the judge called fit in {(odd & ~unfit).sum()}; both merges brighter than the shot {(odd & (l0 > shot) & (l1 > shot)).sum()}, both darker {(odd & (l0 < shot) & (l1 < shot)).sum()};'
          f' near a strong light {(odd & near_hot).sum()}, at a step {(odd & step).sum()}; light of the shot at 10, 50, 90 {np.percentile(d["broad"][..., 1][odd], (10, 50, 90)).round(0).tolist()}, of the merge without the rule {np.percentile(off.broad[..., 1][odd], (10, 50, 90)).round(0).tolist()};'
          f' the two merges apart by at the median {np.median(np.abs(l1 - l0)[odd]):.2f} L*; asked at a t of 4 to 16 {(odd & (d["best"] < 16)).sum()}')
    x0, y0 = w.where(0, 0)
    lists = {}
    for name, p in (('put off', put), ('mended', mended), ('suspects', odd)):
        n, which = cv2.connectedComponents(np.uint8(p), connectivity=8)
        its = []
        for q in range(1, n):
            cells = np.argwhere(which == q)
            i, j = cells[np.abs(l0 - shot if name == 'mended' else l1 - shot)[tuple(cells.T)].argmax()]
            at = which == q
            its.append(dict(at=[int(16 * j + 8), int(16 * i + 8)], picture=[int(x0 + 16 * j + 8), int(y0 + 16 * i + 8)], cells=len(cells), plane=int(sharp[i, j]), light=round(float(d['broad'][i, j, 1]), 1),
                            off=[(100 * v[i, j]).round(1).tolist() for v in (e0, e1)], L=[round(float(v[i, j] - shot[i, j]), 2) for v in (l0, l1)], tint=not bool(one_way[i, j]), unfit=bool(unfit[at].mean() >= .5), fit=not bool(unfit[i, j]),
                            hot=bool(near_hot[at].any()), step=bool(step[at].any())))
        lists[name] = its
        size, move = np.array([q['cells'] for q in its]), np.array([q['L'][1] for q in its])
        print(f'PLACES {name}: {len(its)}; of one cell {(size == 1).sum()}, two to four {((size > 1) & (size < 5)).sum()}, five and more {(size > 4).sum()}, the largest {size.max()}')
        if name == 'put off':
            word = lambda q: 'the judge is unfit' if q['unfit'] else ('a tint' if q['tint'] else 'light') + (', brighter' if max(q['off'][1], key=abs) > 0 else ', darker') + (', near a strong light' if q['hot'] else '') + (', at a step' if q['step'] else '')
            for kind in sorted({word(q) for q in its}, key=lambda k: -sum(word(q) == k for q in its)):
                some = [q for q in its if word(q) == kind]
                print(f'   {kind}: {len(some)} places, {sum(q["cells"] for q in some)} cells; L* from the shot, middle and most: {np.median([abs(q["L"][1]) for q in some]):.2f}, {max(abs(q["L"][1]) for q in some):.2f}')
    pathlib.Path(places).write_text(json.dumps(lists, indent=1) + '\n', 'utf-8')

    print('\nTHE COARSE BAND OF LINE 2, dark cells beside drawing')
    flat = (d['all'] < 4).all(2) & d['inner'] & (m.cells(off.light[..., 1]) < 100) & cost.near(~(d['all'] < 4).all(2), 2)
    c0, c1 = (coarse(m.steady(v.light, *d['noise'])) for v in (off, on))
    both, e = m.cells(one * two), [m.cells(v * v) for v in (c0, c1)]
    along = [(m.cells(v * one) + m.cells(v * two)) / 2 for v in (c0, c1)]
    best = d['all'].max(2)
    for name, p in (('all', flat), ('best t under 1', flat & (best < 1)), ('1 to 2', flat & (best >= 1) & (best < 2)), ('2 to 4', flat & (best >= 2))):
        print(f'   {name}: {p.sum()} cells, red green blue')
        for what, v in (('shared by the two shots', both), ('the merge without the rule', e[0]), ('the merge with it', e[1])):
            print(f'      {what:28} median {np.median(v[p], 0).round(3).tolist()}, mean {v[p].mean(0).round(3).tolist()}')
        print(f'      what the merge shares with the shots, over what they share, all cells together: without {(along[0][p].sum(0) / both[p].sum(0)).round(3).tolist()}, with {(along[1][p].sum(0) / both[p].sum(0)).round(3).tolist()}')
        print(f'      cells whose energy with the rule is over what the shots share and over 1.21 of that without: {((e[1] > np.maximum(both, 1.21 * e[0]))[p]).sum(0).tolist()}; the other way round {((e[0] > np.maximum(both, 1.21 * e[1]))[p]).sum(0).tolist()}')


def suspects(folder, without, with_rule, places, pages, key, only=None):
    from bench import Window
    pages, key, side = pathlib.Path(pages), pathlib.Path(key), 300
    assert not pages.exists() and not key.exists(), 'a folder is there already'
    w, its, lot, some = Window(folder).wide, json.loads(pathlib.Path(places).read_text('utf-8'))['suspects'], np.random.default_rng(47), []
    h, wide = w.shape
    if only:
        named = [[int(v) for v in line.split('at ')[1].split(' ')[0].split(',')] for line in pathlib.Path(only).read_text('utf-8').splitlines() if line.startswith('   at ')]
        its = [s for s in its if s['at'] in named]
        assert len(its) == len(named), 'a place is not in the list'
    for q in lot.permutation(len(its)):
        if only:
            some.append(its[q])
        elif len(some) < 4 and all(max(abs(its[q]['at'][v] - s['at'][v]) for v in (0, 1)) >= side for s in some):
            some.append(its[q])
    light, said, names = cost.folds(w, (without, with_rule)), [], []
    pages.mkdir(parents=True)
    key.mkdir(parents=True)
    for n, s in enumerate(some, 1):
        (x, y), k = s['at'], s['plane']
        cx, cy = (int(np.clip(v - side // 2, cost.CUT, e - cost.CUT - side)) for v, e in ((x, wide), (y, h)))
        cut, around = np.s_[cy:cy + side, cx:cx + side], np.s_[cy - 64:cy + side + 64, cx - 64:cx + side + 64]
        turns = [min(max(k + v, 0), len(w.numbers) - 1) for v in (-10, -5, 0, 5, 10)]
        shots = {q: np.array(w.planes[q][around], np.float32) for q in dict.fromkeys(turns)}
        print(f"page {n}: {s['cells']} cells, planes {turns} of {len(w.numbers)}, L* from the shot {s['L']}, light of the shot {s['light']}")
        i, j = y - cy + 64, x - cx + 64
        for name, v in [(f'plane {q}', shots[q]) for q in turns] + [('merge without', light[0][around]), ('merge with', light[1][around])]:
            wide_ = m.blur(np.ascontiguousarray(v), 8.)[i - 8:i + 8, j - 8:j + 8].mean((0, 1))
            fine = m.blur(np.ascontiguousarray(v), 1.)[i - 32:i + 32, j - 32:j + 32].reshape(-1, 3).max(0)
            print(f'   {name:14} broad light, red green blue {wide_.round(0).tolist()}; brightest {fine.round(0).tolist()}')
        inner = np.s_[64:-64, 64:-64]
        middle = shots[turns[2]][inner]
        gain = np.median(middle[..., 1]) / np.maximum(np.median(middle.reshape(-1, 3), 0), 1e-3)
        white = np.percentile(middle * gain, 99.8)

        def tile(v, zoom):
            u = np.clip(v * gain / white, 0, 1)
            u = np.where(u <= .0031308, 12.92 * u, 1.055 * u ** (1 / 2.4) - .055)
            u = np.repeat(np.repeat(np.uint8(np.rint(255 * u)), zoom, 0), zoom, 1)
            return cv2.copyMakeBorder(u, 5, 5, 5, 5, cv2.BORDER_CONSTANT, value=(40, 40, 40))
        flip = bool(lot.integers(2))
        a, b = (light[v][cut] for v in ((1, 0) if flip else (0, 1)))
        row = [shots[q][inner] for q in turns]
        files = {'1': [tile(v, 1) for v in row], '2': [tile(v, 2) for v in (a, middle, b)], '3': [tile(v, 2) for v in row[:3]], '4': [tile(v, 2) for v in row[2:]]}
        for name, v in files.items():
            v = np.hstack(v)
            assert max(v.shape) <= 1900
            f = pages / f'{n:02d}-{name}.png'
            f.write_bytes(cv2.imencode('.png', v[..., ::-1])[1].tobytes())
            names.append(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}')
        said.append(dict(page=n, left='on' if flip else 'off', right='off' if flip else 'on', corner=[cx, cy], planes=turns, white=float(white), gain=gain.tolist(), **s))
    (pages / 'pages.sha256').write_text('\n'.join(names) + '\n', 'utf-8', newline='\n')
    (key / 'key.json').write_text(json.dumps(dict(words='on, off: the haze rule', pages=said), indent=1) + '\n', 'utf-8', newline='\n')
    for f in (pages / 'pages.sha256', key / 'key.json'):
        print(f, hashlib.sha256(f.read_bytes()).hexdigest())


def sheet(folder, without, with_rule, places, earlier, finish, master, pages, key):
    from bench import Window, stack, through
    pages, key = pathlib.Path(pages), pathlib.Path(key)
    assert not pages.exists() and not key.exists(), 'a folder is there already'
    w, lists, lot, some = Window(folder).wide, json.loads(pathlib.Path(places).read_text('utf-8')), np.random.default_rng(SEED + 2), []
    (h, wide), half = w.shape, SIDE // 2
    by = {name: {tuple(q['at']): q for q in lists[name]} for name in lists}
    for s in json.loads(pathlib.Path(earlier).read_text('utf-8'))['pages']:
        if s['kind'] in ('by lot', 'mended'):
            some.append(dict(by['put off' if s['kind'] == 'by lot' else 'mended'][tuple(s['at'])], kind=s['kind']))
    farther = lambda q: abs(q['L'][1]) - abs(q['L'][0])
    fit = [q for q in lists['put off'] if q['fit']]
    held = [q for q in fit if abs(q['L'][1]) >= 1 and farther(q) >= .5]
    some += [dict(q, kind='worst') for q in sorted(fit, key=lambda q: -farther(q))[:4]]
    some.append(dict(max(lists['put off'], key=lambda q: q['cells']), kind='largest'))
    taken, n, its = {tuple(s['at']) for s in some if s['kind'] != 'mended'}, 0, [held[q] for q in lot.permutation(len(held))]
    for apart in (400, 300, 200, 100, 1):
        for q in its:
            if n < 5 and tuple(q['at']) not in taken and all(max(abs(q['at'][0] - s['at'][0]), abs(q['at'][1] - s['at'][1])) >= apart for s in some):
                some.append(dict(q, kind='one of the seen', apart=apart))
                n += 1
    print(f'{len(held)} places are held to be seen; pages: {[(k, sum(s["kind"] == k for s in some)) for k in dict.fromkeys(s["kind"] for s in some)]}; the five lie {[s["apart"] for s in some if "apart" in s]} px from the others', flush=True)
    print('the worst, without and with:', [(s['at'], s['L']) for s in some if s['kind'] in ('worst', 'largest')], flush=True)
    seen_twice = [(a, b) for a in range(len(some)) for b in range(a) if some[a]['at'] == some[b]['at']]
    print(f'places that come twice: {len(seen_twice)}', flush=True)
    t = through(finish, on=stack(master))
    x0, y0 = w.where(0, 0)
    assert not np.load(t._folder / 'drawn.npy', mmap_mode='r')[y0:y0 + h, x0:x0 + wide].any(), 'this store keeps the finish\'s own light in places'
    light = cost.folds(w, (without, with_rule))
    part = lambda its: np.array(its.codes[y0 - its.corner[1]:y0 - its.corner[1] + h, x0 - its.corner[0]:x0 - its.corner[0] + wide])
    for s in some:
        x, y = s['at']
        s['corner'] = [int(np.clip(x - half, cost.CUT, wide - cost.CUT - SIDE)), int(np.clip(y - half, cost.CUT, h - cost.CUT - SIDE))]
    cut = lambda s, by=0: np.s_[s['corner'][1] - by:s['corner'][1] + SIDE + by, s['corner'][0] - by:s['corner'][0] + SIDE + by]
    runs = []
    for q, s in enumerate(some):
        for run in runs:
            if all(max(abs(s['corner'][v] - some[p]['corner'][v]) for v in (0, 1)) >= SIDE + 100 for p in run):
                run.append(q)
                break
        else:
            runs.append([q])
    print(f'{len(runs)} runs for the shots', flush=True)
    merges, shots = [part(t.lay((w, v), bare=True)) for v in light], {}
    for run in runs:
        u = light[1].copy()
        for q in run:
            u[cut(some[q], 50)] = np.asarray(w.planes[some[q]['plane']], np.float32)[cut(some[q], 50)]
        its = part(t.lay((w, u), bare=True))
        for q in run:
            shots[q] = its[cut(some[q])].copy()
    pages.mkdir(parents=True)
    key.mkdir(parents=True)
    names, said = [], []

    def tile(v, s, zoom):
        """The picture, and round it a rim with a mark where the place stands."""
        v, rim = np.repeat(np.repeat(np.uint8(v // 257), zoom, 0), zoom, 1), 10
        out = np.full((v.shape[0] + 2 * rim, v.shape[1] + 2 * rim, 3), 40, np.uint8)
        out[rim:-rim, rim:-rim] = v
        x, y = ((s['at'][q] - s['corner'][q]) * zoom + rim for q in (0, 1))
        for cut_ in (np.s_[:rim - 3, x - 8 * zoom:x + 8 * zoom], np.s_[3 - rim:, x - 8 * zoom:x + 8 * zoom], np.s_[y - 8 * zoom:y + 8 * zoom, :rim - 3], np.s_[y - 8 * zoom:y + 8 * zoom, 3 - rim:]):
            out[cut_] = 200
        return out
    for n, q in enumerate(lot.permutation(len(some)).tolist(), 1):
        s, flip = some[q], bool(lot.integers(2))
        left, right = (merges[v][cut(s)] for v in ((1, 0) if flip else (0, 1)))
        two = np.hstack([tile(left, s, 2), tile(right, s, 2)])
        low = np.full_like(two, 40)
        its = tile(shots[q], s, 2)
        low[:, (low.shape[1] - its.shape[1]) // 2:(low.shape[1] + its.shape[1]) // 2] = its
        files = {'1': np.hstack([tile(left, s, 1), tile(right, s, 1)]), '2': two, '3': np.hstack([tile(v, s, 1) for v in (left, shots[q], right)]), '4': np.vstack([two, low])}
        for name, v in files.items():
            assert max(v.shape) <= 1900
            f = pages / f'{n:02d}-{name}.png'
            f.write_bytes(cv2.imencode('.png', v[..., ::-1])[1].tobytes())
            names.append(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}')
        said.append(dict(page=n, left='on' if flip else 'off', right='off' if flip else 'on', **s))
    (pages / 'pages.sha256').write_text('\n'.join(names) + '\n', 'utf-8', newline='\n')
    (key / 'key.json').write_text(json.dumps(dict(words='on, off: the haze rule', pages=said), indent=1) + '\n', 'utf-8', newline='\n')
    for f in (pages / 'pages.sha256', key / 'key.json'):
        print(f, hashlib.sha256(f.read_bytes()).hexdigest())


if __name__ == '__main__':
    {'told': told, 'sheet': sheet, 'suspects': suspects}[sys.argv[1]](*sys.argv[2:])
