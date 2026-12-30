"""Tight pages of two animals, the beetle and the scarab (the dragonfly stays out): how plain is the harm of line 6, at the marked square alone? For a reader who saw no page of this lane. Nothing is folded.

Run: python -B tight.py places <animal> <scratch file for its places> <folder of the window> <fold without> <fold with> <count file> <cost.py's reading> <broad.py's reading> <rings.py's tops> [<master, for the display> <stops or auto>]
     python -B tight.py lights <scratch file for its lights> <folder of the window> <fold without> <fold with> <count file> <cost.py's reading>        the scarab alone
     python -B tight.py pages <new folder> <new folder for the key> <terms.json: {"beetle": {"finish", "master"}, "scarab": the same}> <file of places or lights> [...]

THE TERMS, the reader's (reviews/lines-read.md, tenth section, B), and my readings, FIXED BEFORE any place was drawn:
PLACES. Cells farther from the sharp shot with the rule: 1 L* or more off and .5 or more farther than without it, the pair's two shots within 5 in 100; the mirror for the partners. By lot over places (cells that touch),
the farthest cell of each; eight an animal, or all if fewer; the three places of the scarab are laid together. A partner by lot among the mirror's places whose move in L* is the same within a fifth. No two within 100 px
in one window. If a place has no partner, the next is drawn. Mine: a cell that rings.py takes out is no place, for the third question goes by the shot. Seed 53.
L*: on the beetle as in broad.py, green through the two curves of the chosen picture. On the scarab no curve was written down before, so it is luminance through a plain display: linear light in the master's colours, some
stops brighter, the curve of sRGB. The stops are set by a rule: the middle cell of strong green in place comes to L* 50; `auto` says it for each of its three places, the middle one of the three numbers is taken, and the places are drawn anew with that. It picks cells and
judges no picture.
PAGES, with points 1 and 2 of the reader's thirteenth section, D. 100 px a side, the marked square of 32 px in the middle shown by ticks at the edge. Files: -1 the two merges at native size, -2 at 4 times, -3 merge, both shots of
the pair, merge at native size, -4 the same at 4 times. Sides, the order of the two shots and the order of the pages by lot over all kinds. Every picture through the chosen finish of its animal, from a store where the
finish kept no light of its own. No glint layer and no restoration anywhere. Both finishes stand over the merge that the chosen picture was made of; beside the light laid in they give the tone, the outline and the wide level of light, which is of a merge with the rule on every side alike. First it is asked whether a window's own
merge laid in lies in the right place and has the right light: its fine detail must be most alike with no shift, against a shift of one px to each side, and the brightest colour must stand within 5 in 100 of the finished
picture's at the middle px, in dark, middle and bright parts apart. CHANGED before any page was drawn, after the beetle had missed the first form of it, "the middle px parts by 3 in 100 at most" (11.5): the finished picture
has the glint layer and the restoration, which the kept planes have not, so single px must part. Both arms and both shots go the same way, so what differs between tiles is not of the finish.
SMALL LIGHTS, the scarab alone. Points of line 5 that touch within 4 px, any colour, are one light. Eight by lot of those halved, over the three places, and for each a partner by lot of those brought back whose height in the
sharp shot is the same within a fifth. No two pages of any kind within 100 px in one window. Told for every light halved: in how many shots of the stack the point stands, and in how many it has half its height or more. A real
glint is small in a few and broad in the others; a stuck site is one px in all.
THE QUESTIONS, for the square alone. First from -1 and -2: a) Is there on one side a patch with a border, or a tint, that the other has not? b) Or is one side only lighter or darker as a whole? c) Is there a small light that one side
lacks or has dimmer? For each: which side, and how plain at native size (plain, faint, not seen)? Then from -3 and -4: d) which side has the square's light and colour? e) Is the small light in both shots, in one, in none?
THE LIMITS. For each reader by himself. Places: he names the right side with the shots at 3 of 4 of the partners, or the look is too weak and says nothing. The harm is SEEN on an animal if on a quarter or more of its eight the
rule's side has a patch or a tint that is plain at native size. "Only lighter or darker", plain at native size, is told by itself. Lights: he names the right side at 6 of the 8 partners, or the look is too weak. The loss is
SEEN if at 2 or more of the 8 the rule's side lacks, plainly at native size, a light that both shots have. How often the partners are plain on the other side is told beside it. It lifts no line: what is missed stays missed."""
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
import broad
import cost
import measure as m
import rings

SIDE, MARK, MANY, SEED = 100, 32, 8, 53
LUMA = np.float32([.2126, .7152, .0722])


def star(y):
    y = np.clip(y, 0, 1)
    return np.where(y > (6 / 29) ** 3, 116 * np.cbrt(np.maximum(y, 1e-9)) - 16, 903.3 * y)


def places(animal, to, folder, without, with_rule, count, read, read2, tops, master=None, stops=None):
    from bench import Window
    to, w, d = pathlib.Path(to), Window(folder).wide, cost.given(count, read, cost.CUT)
    assert not to.exists(), 'the file is there'
    light, base = cost.folds(w, (without, with_rule)), d['place'] & d['inner'] & d['asked']
    wide = [m.cells(m.blur(v, 8.)) for v in light]
    colour = None
    if master:
        import dragonfly
        colour = dragonfly.crops(w, (master, master))[1]
        at = np.median((d['broad'] @ colour @ LUMA)[base & (d['best'] >= 16)])
        stops = float(np.log2(((50 + 16) / 116) ** 3 / at)) if stops == 'auto' else float(stops)
        looks = lambda v: star(v @ colour @ LUMA * 2 ** stops)
    else:
        looks = lambda v: broad.looks(v[..., 1])
    with np.load(read2) as z:
        fit = np.abs(z['broad2'] / np.maximum(d['broad'], 1e-3) - 1).max(2) < broad.UNFIT
    with np.load(count) as z:
        sharp = z['sharp'][..., 1].astype(int)
    with np.load(pathlib.Path(count).with_suffix('.drawing.npz')) as z:
        pair = z['t'][..., 1].argmax(0)
    with np.load(tops) as z:
        out = rings.ringed(z['high'], sharp)
    whole, (h, wide_) = np.zeros(base.shape, bool), w.shape                      # a page lies where the folds have light of their own
    c = (cost.CUT + SIDE // 2) // 16 + 1
    whole[c:(h - cost.CUT - SIDE // 2) // 16, c:(wide_ - cost.CUT - SIDE // 2) // 16] = True
    shot, l0, l1 = (looks(v) for v in (d['broad'], *wide))
    d0, d1, ok, lists = np.abs(l0 - shot), np.abs(l1 - shot), base & fit & ~out & whole, {}
    for name, here, move in (('harmed', (d1 >= 1) & (d1 - d0 >= .5), d1 - d0), ('partner', (d0 >= 1) & (d0 - d1 >= .5), d0 - d1)):
        n, which = cv2.connectedComponents(np.uint8(here & ok), connectivity=8)
        best = {}
        for i, j in np.argwhere(which).tolist():
            q = which[i, j]
            if q not in best or move[i, j] > move[best[q]]:
                best[q] = (i, j)
        lists[name] = [dict(at=[16 * j + 8, 16 * i + 8], planes=[int(sharp[i, j]), int(2 * pair[i, j] + 1 - sharp[i, j])], move=round(float(move[i, j]), 3), L=[round(float(v[i, j] - shot[i, j]), 2) for v in (l0, l1)]) for i, j in best.values()]
        print(f'{animal}, {name}: {(here & ok).sum()} cells in {n - 1} places; {(here & base & fit & out).sum()} more are ringed and not drawn')
    to.write_text(json.dumps(dict(animal=animal, folder=str(folder), folds=[str(without), str(with_rule)], colour=None if colour is None else colour.tolist(), stops=stops, **lists)) + '\n', 'utf-8')
    print(f'   stops {stops}')


def lights(to, folder, without, with_rule, count, read):
    from bench import Window
    to, w, d = pathlib.Path(to), Window(folder).wide, cost.given(count, read, cost.CUT)
    assert not to.exists(), 'the file is there'
    off, on = (cost.Merge(v, d) for v in cost.folds(w, (without, with_rule)))
    size = [16 * v for v in d['best'].shape]
    s = np.s_[:size[0], :size[1]]
    stand = d['top'][s] & d['also'][s] & m.spread(d['place'] & d['inner'])[..., None]
    h0, h1, its = off.high[s], on.high[s], d['high'][s]
    seen = stand & (np.maximum(h0, h1) >= its / 4)
    with np.load(count) as z:
        sharp = z['sharp'][..., 1].astype(int)
    with np.load(pathlib.Path(count).with_suffix('.drawing.npz')) as z:
        pair = z['t'][..., 1].argmax(0)
    lists = {}
    for name, p in (('lost', seen & (h1 < h0 / 2)), ('back', seen & (h0 < h1 / 2))):
        n, which = cv2.connectedComponents(cv2.dilate(np.uint8(p.any(2)), np.ones((5, 5), np.uint8)), connectivity=8)
        best = {}
        for y, x, c in np.argwhere(p).tolist():
            q = which[y, x]
            best.setdefault(q, []).append((float(its[y, x, c]), y, x, c))
        lists[name] = []
        for some in best.values():
            high, y, x, c = max(some)
            i, j = y // 16, x // 16
            lists[name].append(dict(at=[x, y], colour=c, colours=len({q[3] for q in some}), points=len(some), move=high, heights=[round(float(v[y, x, c]), 1) for v in (off.high, on.high)], planes=[int(sharp[i, j]), int(2 * pair[i, j] + 1 - sharp[i, j])], stands=0, half=0))
        print(f'{name}: {int(p.sum())} points, {n - 1} lights')
    for k in range(len(w.numbers)):
        p = np.array(w.planes[k], np.float32, order='C')
        near, high = cost.points(p, d['noise'])[1:]
        high = cv2.dilate(high, cost.BLOCK)
        for q in lists['lost'] + lists['back']:
            (x, y), c = q['at'], q['colour']
            q['stands'] += int(near[y, x, c])
            q['half'] += int(high[y, x, c] >= q['move'] / 2)
    for name in lists:
        a, b = (np.array([q[k] for q in lists[name]]) for k in ('stands', 'half'))
        print(f'   {name}: of {len(w.numbers)} shots the point stands in, at 0, 10, 50, 90, 100 of 100 lights: {np.percentile(a, (0, 10, 50, 90, 100)).round(0).tolist()}; at half its height or more in {np.percentile(b, (0, 10, 50, 90, 100)).round(0).tolist()}; in over half of all shots {(b > len(w.numbers) / 2).sum()} lights')
        for q in lists[name] if name == 'lost' else ():
            print(f"      {q['at']} {'red green blue'.split()[q['colour']]}, {q['points']} points: height {q['move']:.0f} in the shot, {q['heights'][0]} without the rule, {q['heights'][1]} with it; stands in {q['stands']}, half its height in {q['half']}")
    to.write_text(json.dumps(dict(animal='small lights of the scarab', finish='scarab', folder=str(folder), folds=[str(without), str(with_rule)], stops=None, colour=None, harmed=lists['lost'], partner=lists['back'])) + '\n', 'utf-8')


def inside(s):
    """The whole page lies where the folds have light of their own."""
    h, wide = FILES[s['window']]['shape']
    return all(cost.CUT + SIDE // 2 <= v < n - cost.CUT - SIDE // 2 for v, n in zip(s['at'], (wide, h)))


def drawn(animals):
    """Eight places an animal and their partners."""
    lot, some = np.random.default_rng(SEED), []
    where = {n: str(pathlib.Path(f['folder'])) for n, f in FILES.items()}
    for animal, windows in animals.items():
        pool = {k: [dict(s, window=n) for n in windows for s in FILES[n][k]] for k in ('harmed', 'partner')}
        mine, order = [], lot.permutation(len(pool['harmed'])).tolist()
        free = lambda s, more=(): all(where[s['window']] != where[t['window']] or max(abs(s['at'][0] - t['at'][0]), abs(s['at'][1] - t['at'][1])) >= SIDE for t in (*some, *mine, *more)) and inside(s)
        for q in order:
            s = pool['harmed'][q]
            if len(mine) == 2 * MANY or not free(s):
                continue
            like = [t for t in pool['partner'] if abs(t['move'] - s['move']) <= s['move'] / 5 and free(t, (s,))]
            if like:
                t = like[int(lot.integers(len(like)))]
                mine += [dict(s, animal=animal, kind='harmed', pair=len(mine) // 2), dict(t, animal=animal, kind='partner', pair=len(mine) // 2)]
        print(f'{animal}: {len(mine) // 2} places and their partners, of {len(order)}; moves {[s["move"] for s in mine if s["kind"] == "harmed"]}')
        some += mine
    return lot, some


def finished(terms):
    """The prepared finish of an animal, which keeps no light of its own."""
    from bench import stack, through
    t = through(terms['finish'], on=stack(terms['master']))
    assert not np.load(t._folder / 'drawn.npy', mmap_mode='r').any(), 'this store keeps the finish\'s own light in places'
    return t


def pages(folder, key, terms, *files):
    from bench import Window
    folder, key, terms = pathlib.Path(folder), pathlib.Path(key), json.loads(pathlib.Path(terms).read_text('utf-8'))
    assert not folder.exists() and not key.exists(), 'a folder is there already'
    FILES.update({n: json.loads(pathlib.Path(f).read_text('utf-8')) for n, f in enumerate(files)})
    animals = {}
    for n, f in FILES.items():
        f['shape'] = Window(f['folder']).wide.shape
        animals.setdefault(f['animal'], []).append(n)
    assert all(len({FILES[n]['stops'] for n in its}) == 1 for its in animals.values()), 'one display for all places of an animal'
    lot, some = drawn(animals)
    by = {}
    for s in some:
        by.setdefault(FILES[s['window']]['folder'], []).append(s)
    for place, its in by.items():
        f = FILES[its[0]['window']]
        w, t = Window(place).wide, finished(terms[f.get('finish', f['animal'])])
        light, (h, wide), (x0, y0) = cost.folds(w, f['folds']), w.shape, w.where(0, 0)
        cut = lambda s, by=0: np.s_[s['at'][1] - SIDE // 2 - by:s['at'][1] + SIDE // 2 + by, s['at'][0] - SIDE // 2 - by:s['at'][0] + SIDE // 2 + by]

        def part(v, codes=None):
            q = t.lay((w, v), bare=True) if codes is None else codes
            return np.array(q.codes[y0 - q.corner[1]:y0 - q.corner[1] + h, x0 - q.corner[0]:x0 - q.corner[0] + wide])
        a, b = part(np.array(w.whole, np.float32, order='C')).astype(np.int32), part(None, t.bare).astype(np.int32)
        fine = [(lambda g: g - cv2.GaussianBlur(g, (0, 0), 6))(np.float32(v[..., 1])) for v in (a, b)]
        alike = {q: float(np.corrcoef(fine[0][40:-40, 40:-40].ravel(), np.roll(fine[1], q, (0, 1))[40:-40, 40:-40].ravel())[0, 1]) for q in ((0, 0), (0, 1), (1, 0), (0, -1), (-1, 0))}
        top = [v.max(2) for v in (a, b)]
        off = [float(np.median(top[0][p] / top[1][p])) for p in ((top[1] >= 257 * lo) & (top[1] < 257 * hi) for lo, hi in ((8, 32), (32, 96), (96, 257)))]
        print(f'{f["animal"]}, {w.shape}: the window\'s own merge through the finish against the finished picture: fine detail alike {[round(v, 3) for v in alike.values()]} (no shift, then one px to each side); light over its light, dark, middle, bright: {[round(v, 3) for v in off]}', flush=True)
        assert max(alike, key=alike.get) == (0, 0) and all(abs(v - 1) <= .05 for v in off), 'the prepared finish is not this picture'
        del fine, top
        both, runs = [np.uint8(part(v) // 257) for v in light], []
        for s in its:
            s['tiles'], s['picture'] = [v[cut(s)].copy() for v in both], [int(x0 + s['at'][0]), int(y0 + s['at'][1])]
            for run in runs:
                if all(max(abs(s['at'][q] - r['at'][q]) for q in (0, 1)) >= SIDE + 100 for r in run):
                    run.append(s)
                    break
            else:
                runs.append([s])
        for run in runs:
            for which in (0, 1):
                u = light[1].copy()
                for s in run:
                    u[cut(s, 50)] = np.asarray(w.planes[s['planes'][which]], np.float32)[cut(s, 50)]
                v = np.uint8(part(u) // 257)
                for s in run:
                    s['tiles'].append(v[cut(s)].copy())
        del light, both, a, b

    def tile(v, zoom):

        v, rim = np.repeat(np.repeat(v, zoom, 0), zoom, 1), 10
        out = np.full((v.shape[0] + 2 * rim, v.shape[1] + 2 * rim, 3), 40, np.uint8)
        out[rim:-rim, rim:-rim] = v
        for q in ((SIDE - MARK) // 2 * zoom + rim, (SIDE + MARK) // 2 * zoom + rim - 1):    # the two ends of the square, on each side
            for a in (np.s_[:rim - 3, q], np.s_[3 - rim:, q], np.s_[q, :rim - 3], np.s_[q, 3 - rim:]):
                out[a] = 220
        return out
    folder.mkdir(parents=True)
    key.mkdir(parents=True)
    names, said = [], []
    for n, q in enumerate(lot.permutation(len(some)).tolist(), 1):
        s, flip = some[q], bool(lot.integers(2))
        a, b, one, two = s.pop('tiles')
        a, b = (b, a) if flip else (a, b)
        s['turned'] = bool(lot.integers(2))                                     # the shots: the sharp one first, or the other
        one, two = (two, one) if s['turned'] else (one, two)
        for name, its, zoom in (('1', (a, b), 1), ('2', (a, b), 4), ('3', (a, one, two, b), 1), ('4', (a, one, two, b), 4)):
            f = folder / f'{n:02d}-{name}.png'
            f.write_bytes(cv2.imencode('.png', np.hstack([tile(v, zoom) for v in its])[..., ::-1])[1].tobytes())
            names.append(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}')
        said.append(dict(page=n, left='on' if flip else 'off', right='off' if flip else 'on', **s))
    (folder / 'pages.sha256').write_text('\n'.join(names) + '\n', 'utf-8', newline='\n')
    (key / 'key.json').write_text(json.dumps(dict(words='on, off: the haze rule; harmed: farther with it, or a small light halved; partner: nearer with it by as much, or a small light brought back', pages=said), indent=1) + '\n', 'utf-8', newline='\n')
    for f in (folder / 'pages.sha256', key / 'key.json'):
        print(f, hashlib.sha256(f.read_bytes()).hexdigest())


FILES = {}
if __name__ == '__main__':
    dict(places=places, lights=lights, pages=pages)[sys.argv[1]](*sys.argv[2:])
