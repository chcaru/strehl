"""Part 2 of pass-lines.md, and the lines h to k that each window must meet first. Kept windows are read only; no program is started.

Run: python -B count.py read <animal> <folder of a kept window> <a file to keep> [<map.txt of another window of the same render>]
     python -B count.py small ...                                 the same with cells of 8 px, on which no line hangs
     python -B count.py plant <the file> <the folder> [<map>]     lines i and j: a texture planted at three rates of blur, and the planes in an order by lot
     python -B count.py tell <file> [<file> ...]                  the counts and the verdicts; the files of one animal are added
<animal>: beetle, scarab or dragonfly. The label of the older window of a place takes a word more, as beetle-older: it is told, and no verdict counts it."""
import json
import os
import pathlib
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'scripts')]
import filled
import measure as m

F = np.float32
BINS = (4, 8), (8, 16), (16, np.inf)
DISC = {'beetle': 1.7, 'dragonfly': .87, 'scarab': .75}         # px of radius a plane, the reader's figures out of the records
PLANTED, SEED, SIZE, TURN = (6, 12, 24), 29, 24, 4              # t; the lot; px, and px of soft rim
PARTS = .5, 1, 2                                                # of that animal's disc; each has 400 cells of its own, 200 a colour, where the window has room
ASKED = (0, 'red'), (2, 'blue'), (4, 'blue, rows laid straight')


def opened(animal, folder, map_file=None):
    from bench import Window
    w = Window(folder).wide
    return w, filled.Lies(w, animal.split("-")[0], map_file)


class Rows:
    """In the blue cells that are asked: the shared energy of the px that a filled row feeds, against those of rows of the same rest of six that were read."""

    def __init__(self):
        self.last, self.sum, self.many = None, np.zeros(2), np.zeros(2)

    def __call__(self, d, k, p):
        f = m.fine(m.steady(np.ascontiguousarray(p[..., 2]), *d.noise))
        masks = [d.lies.bad(k), d.lies.like(k)]
        if self.last is not None:
            here = m.spread(d.asked[..., 2] & (d.pair[..., 2] == k - 1))
            cut = np.s_[:here.shape[0], :here.shape[1]]
            both = f[cut] * self.last[0][cut]
            for q in (0, 1):
                line = (masks[q] & self.last[1][q])[:here.shape[d.lies.axis]]
                its = here & (line[None] if d.lies.axis else line[:, None])
                self.sum[q] += both[its].sum()
                self.many[q] += its.sum()
        self.last = f, masks


def read(animal, folder, to, map_file=None, small=False):
    w, lies = opened(animal, folder, map_file)
    whole, noise = w.whole, m.model(w)
    for cell, tail in ((8, ".8px"),) if small else ((16, ""),):
        rows = Rows() if cell == 16 else None
        d = m.Drawing(lambda k: np.ascontiguousarray(w.planes[k]), len(w.numbers), noise[:2], lies, cell=cell, also=rows)
        assert whole.shape[:2] == d.shape
        out = dict(up=d.times(whole), mean=d.times(d.average), quiet=d.unshared(), wrong=d.unshared(2), lines=m.STRONG, animal=animal, how=noise[2])
        out |= {k: getattr(d, k) for k in ('kinds', 'why', 'best', 'have', 'sharp', 'noise', 'n')}
        for strong in (2, 8):
            out[f'kinds_{strong}'], out[f'why_{strong}'] = d.sort(strong), d.why
        d.sort()
        green = d.asked[..., 1]
        out['wide'] = np.median(d.wide(1, green)) if green.any() else np.nan
        if rows:
            out['rows'] = rows.sum[0] / rows.many[0] / (rows.sum[1] / rows.many[1]) if rows.many.all() and rows.sum[1] else np.nan
            m.save(d, pathlib.Path(to).with_suffix('.drawing.npz'))
        np.savez(to.replace(".npz", tail + ".npz"), **out)
        del d
    print(animal, 'read:', len(w.numbers), 'planes, noise', np.round(noise[:2], 3), noise[2])


class Plant:
    """A texture in one colour alone, laid on the planes as they are read, in cells by lot without drawing."""

    def __init__(self, d, disc, seed=SEED):
        lot, self.noise, self.its = np.random.default_rng(seed), d.noise, []
        plain = (d.best < m.STRONG).all(2) & ~d.edge & ~d.bright.any(0)
        free, places = plain.copy(), np.argwhere(plain)
        unit = d.plain
        for i, j in places[lot.permutation(len(places))]:
            if len(self.its) == 400 * len(PARTS):
                break
            if not free[i, j]:
                continue
            free[max(i - 2, 0):i + 3, max(j - 2, 0):j + 3] = False              # 24 px, and no other one within reach of it
            q = len(self.its)
            c, t, part = (0, 2)[q % 2], PLANTED[q // 2 % 3], PARTS[q // 6 % 3]
            rate = part * disc
            a = m.blur(lot.standard_normal((96, 96), F), 1.)
            far = np.maximum(np.abs(np.arange(96) - 47.5) - (SIZE / 2 - TURN), 0) / TURN
            rim = np.cos(np.minimum(far, 1) * np.pi / 2) ** 2
            a = a * F(rim[:, None] * rim)
            u = lot.uniform(m.FAR, d.n - 1 - m.FAR)
            two = [m.fine(m.disc(a, rate * abs(k - u))) for k in range(int(u) - 1, int(u) + 3)]
            best = max(float((x * y)[40:56, 40:56].mean()) for x, y in zip(two, two[1:])) / unit[c]
            self.its.append((i, j, c, t, u, a * F(np.sqrt(t / best)), part, rate))

    def __call__(self, k, p):
        dark, slope = self.noise
        p = p.copy()
        for i, j, c, _, u, a, _, rate in self.its:
            r = rate * abs(k - u)
            if r > 24:
                continue
            y, x = i * m.CELL - 40, j * m.CELL - 40
            y0, x0, y1, x1 = max(y, 0), max(x, 0), min(y + 96, p.shape[0]), min(x + 96, p.shape[1])
            soft, its = m.disc(a, r)[y0 - y:y1 - y, x0 - x:x1 - x], p[y0:y1, x0:x1, c]
            v = m.steady(its, dark, slope)
            p[y0:y1, x0:x1, c] = its + (np.maximum(v + soft, 0) ** 2 - v ** 2) * F(slope / 4)
        return p


def plant(file, folder, map_file=None):
    file = pathlib.Path(file)
    with np.load(file) as z:
        animal, green = str(z['animal']), float(z['wide'])
    w, lies = opened(animal, folder, map_file)
    d, out = m.load(file.with_suffix('.drawing.npz'), lies, pictures=False), {}
    plain = lambda k: np.ascontiguousarray(w.planes[k])
    its = Plant(d, DISC[animal.split('-')[0]])
    e = m.Drawing(lambda k: its(k, plain(k)), d.n, d.noise, lies, pictures=False)
    named = e.asked & (e.kinds == 0)
    for part in PARTS:
        told, wide = {}, []
        mine = [a for a in its.its if a[6] == part]
        for i, j, c, t, *_ in mine:
            wide.append(int((e.t[:, i, j, c] > .5 * e.best[i, j, c]).sum()))
            for layer in ((0,) if c == 0 else (2, 4)):
                told.setdefault(f'{m.LAYERS[layer]}, t {t}', []).append((bool(named[i, j, layer]), int(e.why[i, j, layer]), int(e.kinds[i, j, layer]), float(e.best[i, j, layer])))
        share = {k: [float(np.mean([a[0] for a in v])), len(v), {m.OUT[q]: sum(a[1] == q for a in v) for q in range(6) if any(a[1] == q for a in v)}, float(np.median([a[3] for a in v]))] for k, v in told.items()}
        out[str(part)] = dict(share=share, met={m.LAYERS[layer]: bool(all(share.get(f'{m.LAYERS[layer]}, t {t}', [0])[0] >= .8 for t in (12, 24))) for layer in (0, 2, 4)},
                              planes_over_half=float(np.median(wide)), of_green=green)
        print(f'i. {animal}, {part} of the disc, {len(mine)} planted: over half of its best in {np.median(wide):.0f} planes, green control {green:.0f}; {out[str(part)]["met"]}')
        bare = [a for a in mine if d.t[max(int(a[4]) - m.REACH, 0):int(a[4]) + m.REACH + 2, a[0], a[1], 1].max() < m.WEAK]
        out[str(part)]["where green was under 1 before"] = [len(bare), int(sum(named[a[0], a[1], a[2]] for a in bare))]
        print(f"      of the {len(mine)}, {len(bare)} lie where green was under 1 before the plant; of these {out[str(part)]['where green was under 1 before'][1]} are named alone")
        for k, v in share.items():
            print('     ', k, f'{v[0]:.2f} of {v[1]} named alone; {v[2]}; t found {v[3]:.1f}')
    del e, named, its
    d.power = d.unit = None
    mixed = np.random.default_rng(SEED).permutation(d.n)
    e = m.Drawing(plain, d.n, d.noise, lies, order=mixed, pictures=False)
    many = [int((e.asked[..., c] & (e.kinds[..., c] == 0)).sum()) for c in (0, 2, 4)]
    out['by lot'] = dict(alone=many, cells=int((~e.edge).sum()), met=bool(max(many) <= (~e.edge).sum() / 1000))
    print(f'j. the planes by lot: alone in red, blue, blue straight {many} of {out["by lot"]["cells"]} cells:', 'met' if out['by lot']['met'] else 'NOT MET')
    file.with_suffix('.plant.json').write_text(json.dumps(out, indent=1), 'utf-8')


def animal_of(files, strong=4, doubt=False):
    """The arrays of one animal's windows, end to end: [cell, layer]."""
    some = [np.load(f) for f in files]
    tail = '' if strong == 4 else f'_{strong}'
    layers = some[0]['kinds'].shape[-1]
    pick = [0, 1, 2, 5, 6] if doubt else list(range(min(layers, 5)))
    return some, {k: np.concatenate([z[k + (tail if k in ('kinds', 'why') else '')].reshape(-1, layers)[:, pick] for z in some]) for k in ('kinds', 'why', 'best', 'have', 'sharp', 'up', 'mean')}


def tell(files, strong=4, cell=16, doubt=False):
    some, a = animal_of(files, strong, doubt)
    kinds, why, best, have = (a[k] for k in ('kinds', 'why', 'best', 'have'))
    layers, inside = kinds.shape[1], why[:, 1] != 2
    drawn = ((best[:, :3] >= strong) & inside[:, None]).any(1)
    bright = ((why[:, :3] == 3) & (best[:, :3] >= strong)).any(1)
    asked = why == 0
    print(f'\n{some[0]["animal"]}: {len(some)} window(s), cells of {cell} px, {inside.sum()} of them, {drawn.sum()} with a colour at {strong:g} or more; bright {bright.sum() / max(drawn.sum(), 1):.1%} of those')
    kept = lambda where, c, of='up': a[of][where, c].sum() / have[where, c].sum() if where.any() else np.nan
    mid = lambda where, c: np.median(a['up'][where, c] / have[where, c]) if where.any() else np.nan
    fine = bright.sum() <= .25 * max(drawn.sum(), 1)
    out = dict(animal=str(some[0]['animal']), bright_ok=bool(fine))
    if strong == 4 and cell == 16 and not doubt:
        for z in some:
            ok, fails = (z['quiet'] >= .8) & (z['quiet'] <= 1.25), z['wrong'][2] < .8
            print(f'   h. noise {np.round(z["noise"], 3)} {z["how"]}; not shared, bands of light down: {np.round(z["quiet"], 2).tolist()}; the slope doubled, brightest: {np.round(z["wrong"][2], 2).tolist()};'
                  f' met {ok.all(0).tolist()}, the wrong one fails {fails.tolist()}\n      blue rows fed by a filled one, over read ones: {float(z["rows"]):.3f}')
    for c, name in ASKED[:3 if layers == 5 else 2]:
        g = 3 if c == 4 else 1
        its = asked[:, c] & (why[:, 2] == 0 if c == 4 else True)                # blue counts for "it happens" only where both tellings ask it
        far = a['sharp'][:, c].astype(int) - a['sharp'][:, g]
        both = asked[:, c] & (kinds[:, c] == 3) & asked[:, g]
        spread = np.percentile(far[both], (5, 50, 95)) if both.any() else np.full(3, np.nan)
        print(f'   {name}: does not rise {((why[:, c] == 4)).sum()}, the sensor\'s {(why[:, c] == 5).sum()}, bright {((why[:, c] == 3) & (best[:, c] >= strong)).sum()};'
              f' k. its sharp shot from green\'s, planes at 5, 50, 95 %: {spread}')
        its_green = asked[:, c] & (kinds[:, c] < 3)                             # what the drawn ladder says is lost, in whole or in part: green under 4 in every plane within 8
        power = lambda where: best[where, c].sum()                              # energy over the noise
        print(f'      green under 4 beside it: {its_green.sum() / max(asked[:, c].sum(), 1):.2%} of the cells asked in this colour, {power(its_green) / max(power(asked[:, c]), 1e-9):.2%} of their fine detail by energy,'
              f' {its_green.sum() / inside.sum():.3%} of all cells; green under 1: {(its_green & (kinds[:, c] < 2)).sum() / max(asked[:, c].sum(), 1):.2%} of the cells')
        for q, kind in enumerate(m.KINDS):
            here = asked[:, c] & (kinds[:, c] == q)
            print(f'      {kind:14} {here.sum():6} cells, {here.sum() / inside.sum():7.3%} of all, {here.sum() / max(drawn.sum(), 1):7.3%} of the drawn; kept {kept(here, c):6.3f} (median {mid(here, c):6.3f}); the average of all {kept(here, c, "mean"):6.3f}')
            for lo, hi in BINS:
                part, green = here & (best[:, c] >= lo) & (best[:, c] < hi), asked[:, g] & (best[:, g] >= lo) & (best[:, g] < hi)
                if part.any():
                    print(f'          t {lo:2} to {hi:3}: {part.sum():6} cells, kept {kept(part, c):6.3f}; green of the same t {green.sum():6} cells, {kept(green, g):6.3f}')
        alone, back = its & (kinds[:, c] == 0), (asked[:, c] | (why[:, c] == 5)) & (kinds[:, c] == 0)
        share, most, green = alone.sum() / max(drawn.sum(), 1), back.sum() / max(drawn.sum(), 1), asked[:, g]
        near = bool(np.all(np.abs(spread[[0, 2]]) <= m.REACH))
        out[name] = dict(alone=float(share), with_sensor=float(most), kept=float(kept(alone, c)), control=float(kept(green, g)), near=near,
                         happens=bool(fine and near and share >= .01 and kept(alone, c) < .5 and kept(green, g) >= .8))
        print(f'      alone: {share:.3%} of the drawn, with the sensor\'s put back {most:.3%}; the green control keeps {kept(green, g):.3f}; kinds told apart: {"yes" if near else "NO"}')
    out["blue"]["word"] = word(out)
    return out


def word(r):
    """What blue says on one animal, in both tellings: it happens, it is rare, or neither."""
    its = [r[k] for k in ('blue', 'blue, rows laid straight') if k in r]
    if all(v['happens'] for v in its):
        return 'happens'
    return 'rare' if r['bright_ok'] and all(v['near'] and max(v['alone'], v['with_sensor']) < .01 for v in its) else 'neither'


def verdict(rows, doubted, files):
    """The words of part 2, over the animals. `doubted`: the same rows, with blue's place in doubt by .25 of a row."""
    its = [r for r in rows if '-' not in r['animal']]
    print('\nVERDICT over', [r['animal'] for r in its])
    wide, blue = {r['animal']: r['blue']['word'] for r in doubted}, {}
    for r in its:
        a, b = r['blue']['word'], wide[r['animal']]
        blue[r['animal']] = a if a == b else 'no word'
        print(f'   {r["animal"]}: blue says "{a}", and with a doubt of .25 of a row "{b}"' + ('' if a == b else ': blue has no word on this animal'))
    red, both = [r['animal'] for r in its if r['red']['happens']], [k for k, v in blue.items() if v == 'happens']
    print(f'   it happens: red on {red}, blue in both tellings on {both}:', 'SAID' if max(len(red), len(both)) >= 2 else 'not said')
    planted = {}
    for f in files:
        p = pathlib.Path(f).with_suffix('.plant.json')
        with np.load(f) as z:
            name = str(z['animal'])
        good = p.exists() and (lambda j: all(all(j[k]['met'].values()) for k in ('0.5', '1', '2')) and j['by lot']['met'])(json.loads(p.read_text('utf-8')))
        planted[name] = planted.get(name, True) and good
    rare = [r['animal'] for r in its if r['bright_ok'] and planted[r['animal']] and blue[r['animal']] == 'rare' and r['red']['near'] and max(r['red']['alone'], r['red']['with_sensor']) < .01]
    print(f'   it hardly happens: on {rare}; lines i and j met: {planted}:', 'SAID' if len(rare) >= 2 else 'not said')


if __name__ == '__main__':
    if sys.argv[1] == 'tell':
        by = {}
        for f in sys.argv[2:]:
            with np.load(f) as z:
                by.setdefault(str(z['animal']), []).append(f)
        beside = lambda files, tail: [f.replace('.npz', tail + '.npz') for f in files]
        rows = [tell(v) for v in by.values()]
        print('\nTHE CHECK: the same with blue\'s place in doubt by .25 of a row')
        verdict(rows, [tell(v, doubt=True) for v in by.values()], sys.argv[2:])
        print('\nTHE LADDER: 2 and 8 in the place of the 4, and cells of 8 px. No line hangs on it')
        for v in by.values():
            for strong in (2, 8):
                tell(v, strong)
            if all(map(os.path.exists, beside(v, '.8px'))):
                tell(beside(v, '.8px'), 4, 8)
    else:
        {'read': read, 'plant': plant, 'small': lambda *a: read(*a, small=True)}[sys.argv[1]](*sys.argv[2:])
