"""Question 2: which step makes a thing. All from kept files, and no fold: the light of each step in a square, through the finish's own look.

    WALK=walk-lots python -B steps.py prove            the look of a square alone is the finished file's, at the five boxes and at the calm places; the plain facts of each step there, no thing reckoned
    WALK=walk-lots python -B steps.py plants           line 2.3, first half: a thing of 25 steps planted at three calm places (seed 404) into the merge, the mends and the discs; and nothing planted
    WALK=walk-lots python -B steps.py thing NAME       the walk of one thing, only after the plants have held
    WALK=walk-lots python -B steps.py scales           line 2.6 on both scales; `moves` is its first form, the move after the look beside heights from before it

A step is a state of the light (all but the last are laid over the square alone): near, the mean of the near pair; bare, the mix of the two merges as they were folded; restored, with the glint layer and the
restoration; no grid; filled, what the rows of the finish before the look have made of it; mends. The outline is in every state, as the look puts it on; `filled` without it stands beside the walk. The last step, the
discs, is the finished file itself. g: (step less near) times D over D times D, on T; D the file less near; all three blurred by 1 px."""
import json
import os
import sys


import walk as W
import depths as d
from sharp import THINGS
from walk import both, choose, cv2, np

LOCAL, HERE, X, Y = W.pathlib.Path('G:/strehl-work/qf-n7/local'), W.HERE, both.X, both.Y
LOOK, KEPT = HERE.parents[2] / 'finishes/green-scarab-a2', W.t._folder
os.environ['REMAKE_WORK'] = str(KEPT)
sys.path.insert(0, str(LOOK))
import finals                                                                   # noqa: E402
import light as look                                                            # noqa: E402

up, alpha, held = (np.load(KEPT / f'{n}.npy', mmap_mode='r') for n in ('up-clean', 'alpha', 'held'))
file = np.load(both.OUT / 'finished-both-5.npy', mmap_mode='r')                 # line 0: the picture in the finished file, px for px
mix, nogrid = (np.rot90(both.tifffile.memmap(f, mode='r'), 1) for f in (both.MIX / 'master.tiff', both.NOGRID / 'merge/master.tiff'))
grid, mends = W.grid(), W.mends()
windows = {n: d.whole(n) for n in ('one', 'two')}
matrix = W.t._matrix(windows['one'])
bases = {n: (np.load(both.OUT / f'base-{n}.npy', mmap_mode='r'), both.opened(n).where(0, 0)) for n in windows}
STEPS, OFF, BOX = ['near', 'bare', 'restored', 'no grid', 'filled', 'mends', 'discs'], 76, 6      # px read round a box for the look; px round a box where T may lie
PLAIN = finals.A | dict(press=1., mid=1., fine=1., relief=0., pale=0., quiet=0.)
blur = lambda v: cv2.GaussianBlur(np.float32(v), (0, 0), 1)


class At:
    """An array that stands for the square of the whole that begins at (row, column)."""
    def __init__(self, v, i, j):
        self.v, self.i, self.j = v, i, j

    def __getitem__(self, c):
        return self.v[c[0].start - self.i:c[0].stop - self.i, c[1].start - self.j:c[1].stop - self.j]


def square(box):
    x, y, a, b = box
    return np.s_[y - OFF:y + b + OFF, x - OFF:x + a + OFF]


def through(v, box, outline=True, p=finals.A):
    """The light v of the square round a box through the look of the finish: 16 bits, BOX px round the box."""
    c, (x, y, a, b) = square(box), box
    al = np.array(alpha[c]) if outline else np.full(v.shape[:2], 255, np.uint8)
    M = look.Master.__new__(look.Master)
    M.K, M.fields, (M.H, M.W) = 1., {}, alpha.shape
    M.v, M.a = At(np.float32(v), c[0].start, c[1].start), At(al, c[0].start, c[1].start)
    far = OFF - 43                                                              # the look reads 42 px round what it is asked for
    out = M.window(c[0].start + 43, c[0].stop - 43, c[1].start + 43, c[1].stop - 43, p) * 65535 + .5
    return out.astype(np.uint16)[far - BOX:far + b + BOX, far - BOX:far + a + BOX]


def lay(v, c, parts, hold=True):
    out = np.array(v, np.float32)
    own = np.asarray(held[c]) if hold else np.zeros(out.shape[:2], bool)
    for i, j, w, m in parts:
        i0, i1, j0, j1 = max(i, c[0].start), min(i + m.shape[0], c[0].stop), max(j, c[1].start), min(j + m.shape[1], c[1].stop)
        if i0 < i1 and j0 < j1:
            to, of = np.s_[i0 - c[0].start:i1 - c[0].start, j0 - c[1].start:j1 - c[1].start], np.s_[i0 - i:i1 - i, j0 - j:j1 - j]
            q = np.where(own[to], 0, np.minimum(m[of], 1))[..., None]
            out[to] = np.where(q >= 1, w[of], out[to] + q * (w[of] - out[to]))
    return out


def plane(window, box, *numbers):
    w, c = windows[window], square(box)
    x0, y0 = w.where(0, 0)
    c = np.s_[c[0].start - y0:c[0].stop - y0, c[1].start - x0:c[1].stop - x0]
    return sum(np.array(w.planes[w.numbers.index(n)][c], np.float32) for n in numbers) @ matrix / len(numbers)


def lights(window, box, pair):
    """The light of each step but the discs."""
    c, (base, (x0, y0)) = square(box), bases[window]
    out = {'near': plane(window, box, *pair)}
    at = np.s_[c[0].start - y0:c[0].stop - y0, c[1].start - x0:c[1].stop - x0]
    if min(at[0].start, at[1].start) < 0 or at[0].stop > base.shape[0] or at[1].stop > base.shape[1]:
        raise IndexError('the bare merge does not reach there')
    out['bare'] = np.array(base[at], np.float32) @ matrix
    out['restored'] = np.array(mix[c], np.float32)
    out['no grid'] = lay(mix[c], c, grid, hold=False)
    out['filled'] = lay(up[c], c, grid)
    out['mends'] = lay(out['filled'], c, mends)
    return out


def shown(box):
    x, y, a, b = box
    return np.array(file[y + Y - BOX:y + Y + b + BOX, x - BOX:x + a + BOX])


def thing(D, box, floor=12):
    """T: px where D is 12 steps or more in some colour, gaps of 1 px closed, the pieces that touch the box, 9 px or more together. And whether it reaches the limit."""
    m = np.uint8((np.abs(D) >= floor).any(-1))
    m = cv2.morphologyEx(cv2.copyMakeBorder(m, 2, 2, 2, 2, cv2.BORDER_CONSTANT), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))[2:-2, 2:-2]
    n, which, stat, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    touch = set(np.unique(which[BOX:BOX + box[3], BOX:BOX + box[2]])) - {0}
    T = np.isin(which, [k for k in touch if stat[k, 4] >= 9])
    return T, bool(T[0].any() or T[-1].any() or T[:, 0].any() or T[:, -1].any())


def walked(states, last, box):
    """g of every step by the finished steps, on T."""
    s = {n: blur(np.float32(v) / 257) for n, v in (*states.items(), ('discs', last))}
    D = s['discs'] - s['near']
    T, limit = thing(D, box)
    g = {n: float(((v - s['near'])[T] * D[T]).sum() / (D[T] ** 2).sum()) if T.any() else None for n, v in s.items()}
    return T, limit, D, g


def named(g, order=STEPS):
    """The step where g passes .5 and that alone adds .4 or more, or None."""
    if g['near'] is None:
        return None
    for a, b in zip(order, order[1:]):
        if g[a] < .5 <= g[b]:
            return b if g[b] - g[a] >= .4 else None
    return None


def slopes(v, codes):
    """Steps of the file for one part of the cube root of the light."""
    a, b = np.cbrt(np.maximum(v, 0)), np.float32(codes) / 257
    return np.array([max(np.polyfit(a[..., q].ravel(), b[..., q].ravel(), 1)[0], 1) for q in range(3)], np.float32)


core = lambda v: v[OFF - BOX:-OFF + BOX, OFF - BOX:-OFF + BOX]


def in_light(L, k, T, D_of):
    """g of every step in the cube root of the light before the look, over T: the discs are laid after it and are not in it."""
    s = {n: blur(core(np.cbrt(np.maximum(v, 0)))) * k for n, v in L.items()}
    D = s['mends'] - s['near']
    return {n: float(((v - s['near'])[T] * D[T]).sum() / max((D[T] ** 2).sum(), 1e-9)) for n, v in s.items()}


def calm_places():
    lots = json.loads((HERE / 'lots.json').read_text('utf-8'))
    return lots['calm']


apart = lambda p, q: p['window'] != q['window'] or np.hypot(p['box'][0] + p['box'][2] / 2 - q['box'][0] - q['box'][2] / 2, p['box'][1] + p['box'][3] / 2 - q['box'][1] - q['box'][3] / 2) >= 120


def prove():
    out = {}
    some = [(n, w, (a - X, c - Y, b - a + 1, e - c + 1)) for n, (w, a, b, c, e) in THINGS.items()] + [(f'calm {n}', v[0]['window'], tuple(v[0]['box'])) for n, v in calm_places().items()]
    for n, w, box in some:
        c = square(box)
        now = lay(lay(up[c], c, grid), c, mends)
        a, b = through(now, box).astype(int), shown(box).astype(int)
        L = np.array(up[c], np.float32)
        m, g = np.array(mix[c], np.float32), lay(mix[c], c, grid, hold=False)
        near = [min((float(np.hypot(box[0] + box[2] / 2 - q[0], box[1] + box[3] / 2 - q[1])) - q[2] for q in choose.AGAIN + choose.TOOTH if not W.gone(q)), default=1e6)]
        out[n] = r = {'px': int(a.shape[0] * a.shape[1]), 'px off the file': int((a != b).any(-1).sum()), 'most, parts of 65535': int(np.abs(a - b).max()), 'nearest disc, px': round(near[0], 0),
                      'px of the square that the rows before the look changed': int((np.abs(L - m) > 1e-5 * np.maximum(np.abs(m), 1e-3)).any(-1).sum()), 'that the grid changed': int((g != m).any(-1).sum()),
                      'that a mend changed': int((now != lay(up[c], c, grid)).any(-1).sum()), 'of the box, held by the finish': int(held[box[1]:box[1] + box[3], box[0]:box[0] + box[2]].sum()),
                      'outline in the square: least alpha': int(alpha[c].min())}
        print(n, r, flush=True)
    return {'prove': out}


def plants():
    pool = [p for v in calm_places().values() for p in v]
    some = []
    for k in np.random.default_rng(404).permutation(len(pool)):
        p = pool[int(k)]
        x, y, a, b = p['box']
        p = p | {'box': (x + a // 2 - 6, y + b // 2 - 6, 12, 12)}
        try:
            lights(p['window'], p['box'], p['pair'])
        except IndexError:
            continue
        if all(apart(p, q) for q in some) and alpha[square(p['box'])].min() == 255:
            some.append(p)
        if len(some) == 3:
            break
    out, order = [], ['bare', 'mends', 'discs']
    m = cv2.GaussianBlur(np.pad(np.ones((12, 12), np.float32), OFF), (0, 0), .7)[..., None]
    for p in some:
        box, L, last = p['box'], lights(p['window'], p['box'], p['pair']), shown(p['box'])
        k = slopes(core(L['mends']), last)
        T, limit, _, g = walked({n: through(v, box) for n, v in L.items()}, last, box)
        r = {'at, file': [box[0] + X, box[1] + Y], 'pair': p['pair'], 'nothing planted': {'px of T': int(T.sum()), 'g': {n: v if v is None else round(v, 2) for n, v in g.items()}, 'named': named(g)}}
        for step in order:
            N = {n: ((np.cbrt(np.maximum(v, 0)) + m * 25 / k) ** 3 if step in STEPS[:STEPS.index(n) + 1] else v) for n, v in L.items()}
            S = {n: through(v, box) for n, v in N.items()}
            if step == 'discs':
                end = np.clip(last + core(m) * 25 * 257, 0, 65535).astype(np.uint16)
            else:                                                               # what the plant makes of the last light, on the file
                end = np.clip(last.astype(np.float32) + S['mends'].astype(np.float32) - through(L['mends'], box).astype(np.float32), 0, 65535).astype(np.uint16)
            T, limit, D, g = walked(S, end, box)
            wrong, before = list(STEPS), list(STEPS)
            i = STEPS.index(step)
            j = i + 1 if i + 1 < len(STEPS) else i - 1
            wrong[i], wrong[j] = wrong[j], wrong[i]
            swapped = named({a: g[b] for a, b in zip(STEPS, wrong)})
            before[i], before[i - 1] = before[i - 1], before[i]                 # added after the first run: two steps that both carry the plant change nothing when they change places
            r[step] = {'planted, steps': round(float(np.abs(np.float32(end) - last).max() / 257), 1), 'px of T': int(T.sum()), 'g': {n: v if v is None else round(v, 2) for n, v in g.items()}, 'named': named(g),
                       'right': named(g) == step, 'two steps changed over': swapped, 'changed over with the step before': named({a: g[b] for a, b in zip(STEPS, before)})}
        out.append(r)
        print(json.dumps(r), flush=True)
    right = sum(r[s]['right'] for r in out for s in order)
    bars = {'named right, of 9': right, 'nothing planted, a step named': sum(r['nothing planted']['named'] is not None for r in out), 'changed over, another step named': sum(r[s]['two steps changed over'] != s for r in out for s in order)}
    bars['changed over with the step before, another named'] = sum(r[s]['changed over with the step before'] != s for r in out for s in order)
    print('BARS', bars, flush=True)
    return {'plants': out, 'bars of the plants': bars}


def calm():
    """No thing of the five is read. At one calm place of each patch: the floor of T (the plane 2 off the pair in the place of the picture), and what the walk names where nothing is planted."""
    out = {}
    for n, v in calm_places().items():
        some, rows = [], []
        for p in v:
            if all(apart(p, q) for q in some):
                some.append(p)
        for p in some:
            box = tuple(p['box'])
            r = {'at, file': [box[0] + X, box[1] + Y], 'pair': p['pair']}
            try:
                L = lights(p['window'], box, p['pair'])
                near = blur(np.float32(through(L['near'], box)) / 257)
                r['floor, px'] = [int(thing(blur(np.float32(through(plane(p['window'], box, m), box)) / 257) - near, box)[0].sum()) for m in (min(p['pair']) - 2, max(p['pair']) + 2)]
                T, limit, _, g = walked({k: through(w, box) for k, w in L.items()}, shown(box), box)
                r |= {'px of T': int(T.sum()), 'g': {k: w if w is None else round(w, 2) for k, w in g.items()}, 'named': named(g)}
            except (IndexError, ValueError) as e:
                r['not read'] = str(e)
            rows.append(r)
            print(n, json.dumps(r), flush=True)
        out[n] = rows
    return {'calm': out}


def without():
    """A plain count, no measure: with the mends left out, the px of each box grown by 3 px that differ after the look."""
    out = {}
    for n, (w, a, b, c, e) in THINGS.items():
        box = (a - X, c - Y, b - a + 1, e - c + 1)
        q = square(box)
        filled = lay(up[q], q, grid)
        v, s = (through(z, box).astype(int)[3:-3, 3:-3] for z in (filled, lay(filled, q, mends)))
        d = np.abs(s - v).max(-1)
        out[n] = {'px of the box and 3 px round it': int(d.size), 'differ': int((d > 0).sum()), 'by over 1 step': int((d > 257).sum()), 'the most, steps': round(float(d.max() / 257), 2),
                  'as laid, before the look': int((lay(filled, q, mends) != filled).any(-1)[OFF - 3:-OFF + 3, OFF - 3:-OFF + 3].sum())}
        print(n, out[n], flush=True)
    return {'with the mends left out': out}


def moves():
    """Line 2.6: the most that any px of the box, grown by 3 px, moves from the bare merge to the merge with the glint layer and the restoration, through the look, after a blur of 1 px. The heights are those of line 1.1, whole."""
    out = {}
    for n, high in (('blocks', 20.2), ('ribs', 17.2), ('streak', 35.2), ('spot', 12.4), ('thread', 61.0)):
        w, a, b, c, e = THINGS[n]
        box = (a - X, c - Y, b - a + 1, e - c + 1)
        L = lights(w, box, (61, 82) if n == 'streak' else (100, 101))           # the pair has no part in it
        v, z = (blur(np.float32(through(L[k], box)) / 257) for k in ('bare', 'restored'))
        d = np.abs(z - v).max(-1)[3:-3, 3:-3]
        out[n] = {'height, steps': high, 'a quarter': round(high / 4, 1), 'the most that a px moves, steps': round(float(d.max()), 1), 'word': 'out' if d.max() < high / 4 else 'not ruled out'}
        print(n, out[n], flush=True)
    return {'line 2.6, the glint layer with the restoration': out}


def scales():
    """Line 2.6 anew, by section 19: the height of the thing (the finished picture less its near pair) and the move of the glint layer with the restoration, reckoned alike, once before the look and once after it: a blur of 6 px taken off, a blur of 1 px, the largest colour, the most in the box grown by 3 px."""
    out, g = {}, 24
    first = {'blocks': 20.2, 'ribs': 17.2, 'streak': 35.2, 'spot': 12.4, 'thread': 61.0}
    for n, pairs in {'blocks': [(143, 144)], 'ribs': [(141, 142)], 'streak': [(61, 62), (82, 83)], 'spot': [(129, 130)], 'thread': [(124, 125)]}.items():
        w, a, b, c, e = THINGS[n]
        box = (a - X - 3 - g + BOX, c - Y - 3 - g + BOX, b - a + 7 + 2 * (g - BOX), e - c + 7 + 2 * (g - BOX))          # `through` gives BOX px more on each side: the box grown by 3 px, and g px round it
        L = [lights(w, box, p) for p in pairs]
        cut = lambda v: v[OFF - BOX:v.shape[0] - OFF + BOX, OFF - BOX:v.shape[1] - OFF + BOX]
        after = {k: np.float32(through(L[0][k], box)) / 257 for k in ('bare', 'restored', 'mends')}
        nears = [np.float32(through(v['near'], box)) / 257 for v in L]
        off = int((through(L[0]['mends'], box) != shown(box)).sum())
        k = slopes(cut(L[0]['mends']), through(L[0]['mends'], box))
        root = lambda v: np.cbrt(np.maximum(v, 0)) * k
        most = lambda p, q: float(np.abs(blur(rests.calm(p) - rests.calm(q)))[g:-g, g:-g].max())
        light = lambda v: np.array(v, np.float32)
        old = lambda p, q: rests.height((rests.calm(light(p)) - rests.calm(light(q)))[OFF - BOX + g:-(OFF - BOX + g), OFF - BOX + g:-(OFF - BOX + g)], light(q)[OFF - BOX + g:-(OFF - BOX + g), OFF - BOX + g:-(OFF - BOX + g)], k)
        r = {}
        for name, high, move in (('before the look', min(old(L[0]['mends'], v['near']) for v in L), old(L[0]['restored'], L[0]['bare'])), ('after the look', min(most(after['mends'], v) for v in nears), most(after['restored'], after['bare']))):
            r[name] = {'height, steps': round(high, 1), 'a quarter': round(high / 4, 1), 'the most that a px moves, steps': round(move, 1), 'part of the height': round(move / high, 2), 'under a quarter': move < high / 4}
        out[n] = r | {'height of line 1.1, before the look': first[n], 'px off the finished file': off, 'word': 'out' if all(r[q]['under a quarter'] for q in ('before the look', 'after the look')) else 'not ruled out'}
        print(n, json.dumps(out[n]), flush=True)
    return {'line 2.6 on both scales, the glint layer with the restoration': out}


if __name__ == '__main__':
    OUT = HERE / 'steps.json'
    kept = json.loads(OUT.read_text('utf-8')) if OUT.exists() else {}
    import rests
    kept |= {'prove': prove, 'plants': plants, 'calm': calm, 'without': without, 'moves': moves, 'scales': scales}[sys.argv[1]]()
    OUT.write_text(rests.lines(json.dumps(kept, indent=1)) + '\n', 'utf-8', newline='\n')
