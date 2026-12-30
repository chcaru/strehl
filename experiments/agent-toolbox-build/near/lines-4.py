"""The fourth round's lines 1b to 1i, on two photographs: python -B lines-4.py plants|grain|own|mends three|beetle [always|never]. Line 1c: lines-4.py smeared all. The second lot of 1i: lines-4.py second three|beetle
Line 3h: lines-4.py specks three, with a program and one turn on the graphics card. The others take neither.
Lines 3d and 3e: lines-4.py given three|beetle [always|never]. Lines 3a and 3b: lines-4.py seen all. Lines 3f and 3g: lines-4.py discs all. Line 7, which lights stand on px that the finish holds: lines-4.py held three|beetle

The heights here are the count's own and call nothing of the bench: the brightest px within 1 px, less the median of the ring from 2.8 to 5.6 px, in one colour. Which bench is
asked: PROBE_BENCH, the scripts of a tree; each answer is written under its tag, NEAR_TAG, main or new, and `own` and `mends` read main's answer beside the new one.
Read: kept windows, and what the picture lanes left. Written: NEAR_OUT, lists of places and heights."""
import collections
import json
import os
import pathlib
import sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'reviews' / 'probes-near2'))
import base                                                                     # noqa: E402  the reader's loader, with the guard
from base import COL, IN, R, cv2, light, load, np, root                         # noqa: E402
OUT = pathlib.Path(os.environ.get('NEAR_OUT', 'G:/strehl-work/tb-near3/out'))
TAG = os.environ.get('NEAR_TAG', 'new')
base.OUT = OUT
if not (OUT / 'mends2.json').is_file():
    (OUT / 'mends2.json').write_bytes((HERE.parents[1] / 'quality-fixes-2026-12-18' / 'qf-mends2' / 'mends.json').read_bytes())
RING = (R > 2.8) & (R < 5.6)
MANY, FEW, APART, POOL = 60, 40, 60, 2400
SIX = (3919, 5506), (4068, 5270), (3792, 2660), (4261, 4881), (3183, 2134), (3943, 5329)         # discs of older light that a blind reader read farther from their shot
REAL, BLUR, TRUE, FALSE = 'fell and is real', 'fell and is blur', 'added and is real', 'added and is false'


def tall(v, i, j, c):
    """How high the brightest px within 1 px of a place stands over the ring round it."""
    p = v[i - 6:i + 7, j - 6:j + 7, c]
    return float(p[5:8, 5:8].max() - np.median(p[RING]))


def stands(w, some):
    """[light, plane]: how high each stands in each plane, and that plane's grain there, both in steps of the root of light."""
    a, g = (np.zeros((len(some), len(w.numbers)), np.float32) for _ in 'ab')
    for k in range(len(w.numbers)):
        p, s = w._both(k)
        for q, (i, j, c) in enumerate(some):
            v = root(p[i - 6:i + 7, j - 6:j + 7, c])
            a[q, k], g[q, k] = v[5:8, 5:8].max() - np.median(v[RING]), np.sqrt(max(float(s[i, j]), 0)) / (2 * v[6, 6])
    return a, g


def holds(a, g):
    """Which lights the shots hold, by the words of the lines, and the plane: at 5 grains, .6 of that in a plane beside it, and ten away on both sides under half."""
    out = np.full(len(a), -1)
    n = a.shape[1]
    for q in range(len(a)):
        for k in np.argsort(-a[q])[:5]:
            m = a[q, k]
            if m >= 5 * g[q, k] and max(a[q, x] for x in (k - 1, k + 1) if 0 <= x < n) >= .6 * m and all(a[q, x] < .5 * m for x in (k - 10, k + 10) if 0 <= x < n):
                out[q] = k
                break
    return out


def lot(which, w, v, f):
    """The places of the plants, by lot, once for all: the lights that the shot holds, the empty places, and the colours and planes."""
    file = OUT / f'lot-{which}.npz'
    if file.is_file():
        return dict(np.load(file))
    rng, rv = np.random.default_rng(20261229), root(v)
    top = (f >= cv2.dilate(f, np.ones((3, 3), np.uint8))) & (f < 235)
    top[:40] = top[-40:] = False
    top[:, :40] = top[:, -40:] = False
    some = np.argwhere(top)
    few = lambda p, i, j, c, t: (p[i - 2:i + 3, j - 2:j + 3, c] > p[i - 1:i + 2, j - 1:j + 2, c].max() - t / 2).sum() <= 5
    real = []
    for i, j, c in some[rng.permutation(len(some))]:                            # 12 steps and more at the px, as the reader's smear.py; at most 5 px stand over half of it
        t, m = tall(f, i, j, c), tall(rv, i, j, c)
        if t > 12 and few(f, i, j, c, t) and m > .5 and few(rv, i, j, c, m):
            real.append((i, j, c))
            if len(real) == POOL:
                break
    lit = np.argwhere((f.max(2) > 40) & (f.max(2) < 200))
    lit = lit[(lit > 40).all(1) & (lit < [f.shape[0] - 40, f.shape[1] - 40]).all(1)]
    lit = [(i, j, c) for (i, j), c in zip(lit[rng.permutation(len(lit))[:POOL]], rng.integers(0, 3, POOL))]
    a, g = stands(w, real + lit)
    n = len(real)
    out = dict(real=np.array(real), a=a[:n], g=g[:n], lit=np.array(lit), b=a[n:], h=g[n:], tall=np.array([(tall(f, *q), tall(rv, *q)) for q in real]))
    np.savez(file, **out)
    return out


def hidden(w, hits):
    """The window whose planes have the hits: {k: [(row, column, colour, steps of the root)]}."""
    both, cls = type(w)._both, type(w)

    class Hit(cls):
        def _both(self, k):
            p, s = both(self, k)
            p = np.array(p)
            for i, j, c, t in hits.get(k, ()):
                p[i, j, c] = light(root(p[i, j, c]) + t)
            return p, s

        @property
        def planes(self):
            whole = self

            class Some:
                def __len__(self):
                    return len(whole.numbers)

                def __getitem__(self, k):
                    return whole._both(range(len(whole.numbers))[k])[0]
            return Some()
    w.__class__ = Hit
    return w


def second(which):
    """The second lot of 1i: 40 hits alone, 8 grains high, each where no plane but its own has a quarter of its height. The rule and the seed were committed before it was drawn."""
    file = OUT / f'lot-2-{which}.json'
    w, v, o, _ = load(which)
    f, rv = np.float32(o[..., :3]) / 257, root(v)
    n = len(w.numbers)
    if file.is_file():
        some = json.loads(file.read_text())
    else:
        rng = np.random.default_rng(20261230)
        lit = np.argwhere((f.max(2) > 40) & (f.max(2) < 200))
        lit = lit[(lit > 40).all(1) & (lit < [f.shape[0] - 40, f.shape[1] - 40]).all(1)]
        lit = np.column_stack([lit[rng.permutation(len(lit))], rng.integers(0, 3, len(lit))])        # one order over the window
        some, asked = [], 0
        ring, top = np.argwhere(RING) - 6, np.argwhere(np.ones((3, 3), bool)) - 1
        while len(some) < FEW and asked < len(lit):
            part = lit[asked:asked + 6000]
            i, j, c = part.T
            of = lambda u, t: u[i[:, None] + t[:, 0], j[:, None] + t[:, 1], c[:, None]]
            own, grain, best = 12 + (asked + np.arange(len(part))) % (n - 24), np.zeros(len(part)), np.full(len(part), -np.inf)
            for k in range(n):
                p, s = w._both(k)
                a, mine = root(of(p, top)).max(1) - np.median(root(of(p, ring)), 1), own == k
                grain[mine] = (np.sqrt(np.maximum(s[i, j], 0)) / (2 * root(p[i, j, c])))[mine]
                best[~mine] = np.maximum(best, a)[~mine]
            for q in np.flatnonzero(best < 8 * grain / 4):
                y, x, col, high = (*part[q].tolist(), 8 * float(grain[q]))
                if len(some) < FEW and all(max(abs(y - t[0]), abs(x - t[1])) >= APART for t in some) and tall(f, y, x, col) < 6 and tall(rv, y, x, col) < high / 2:
                    some.append((y, x, col, high, int(own[q])))
            asked += len(part)
        print('drawn', len(some), 'of the first', asked, 'spots of', len(lit), flush=True)
        file.write_text(json.dumps(some))
    z = lot(which, w, v, f)
    ratio = reals(z)[2]
    old, old_f, hits = rv.copy(), f.copy(), {}
    for i, j, c, high, k in some:
        old[i, j, c] += high
        old_f[i, j, c] += high * ratio
        hits.setdefault(k, []).append((i, j, c, high))
    code = lambda u: np.uint16(np.clip(u, 0, 255) * 257 + .5)
    print(which, len(some), 'hits; heights in the root, tenths:', np.round(np.percentile([t[3] for t in some], (10, 50, 90)), 2).tolist(), flush=True)
    return hidden(w, hits), {'hit': [tuple(t[:3]) for t in some]}, light(old), light(rv), code(old_f), code(f)


def reals(z):
    """The lights of 1b: (places, their heights in the finished picture and in the merge, how many steps a step of the root is)."""
    out = []
    for i, j, c in z['real'][holds(z['a'], z['g']) >= 0].tolist():
        if len(out) < MANY and all(max(abs(i - s), abs(j - t)) >= APART for s, t, _ in out):
            out.append((i, j, c))
    those = z['tall'][[int(np.flatnonzero((z['real'] == q).all(1))[0]) for q in out]]
    return out, those, float(np.median(those[:, 0] / those[:, 1]))


def plants(which):
    """The two pictures of 1b, 1d, 1e and 1i, as merges and as finished ones: (window, lists of places, old, new, old finished, new finished)."""
    w, v, o, _ = load(which)
    f = np.float32(o[..., :3]) / 257
    z, rv = lot(which, w, v, f), root(v)
    held = holds(z['a'], z['g'])
    some = collections.defaultdict(list)
    some['real'], those, ratio = reals(z)
    taken = [q[:2] for q in some['real']]
    free = lambda i, j: all(max(abs(i - s), abs(j - t)) >= APART for s, t in taken)
    old, old_f, new, new_f = rv.copy(), f.copy(), rv.copy(), f.copy()
    calm = lambda i, j, c, most: free(i, j) and tall(f, i, j, c) < 6 and tall(rv, i, j, c) < most
    hits, sizes = {}, {'false': [], 'hit': []}
    for q, (i, j, c) in enumerate(z['lit'].tolist()):
        n = len(some['false'])
        tall_ = those[those[:, 1] > 4 * z['b'][q].max()]                        # as high as a light of 1b, of those under a quarter of which every plane stays here: grain alone reaches 1 step
        if n < FEW and len(tall_) and calm(i, j, c, tall_[:, 1].min() / 4):
            high = tall_[(7 * n) % len(tall_)]
            for v_, t in ((old, high[1]), (old_f, high[0])):
                v_[i, j:j + 1 + n % 2, c] += np.float32(t)                      # one px, and two, by turns
            some['false'].append((i, j, c))
            sizes['false'].append(float(high[1]))
            taken.append((i, j))
            continue
        k = 12 + q % (len(w.numbers) - 24)
        high = 8 * z['h'][q, k]                                                 # and nothing beside it but grain
        if n >= FEW and len(some['hit']) < FEW and max(z['b'][q, k - 1:k + 2]) < 3 * z['h'][q, k] and calm(i, j, c, high / 2):
            old[i, j, c] += high
            old_f[i, j, c] += high * ratio
            hits.setdefault(k, []).append((i, j, c, float(high)))
            some['hit'].append((i, j, c))
            sizes['hit'].append(float(high))
            taken.append((i, j))
    for u in (new, new_f):
        for i, j, c in some['real']:                                            # as the reader's smear.py does it; a merge as light
            s, d = np.s_[i - 9:i + 10, j - 9:j + 10, c], np.hypot(*np.mgrid[-9:10, -9:10])
            t, p = np.clip((5 - d) / 1.5, 0, 1), (light(u[s]) if u is new else u[s])
            p = p * (1 - t) + t * cv2.GaussianBlur(p, (0, 0), .7)
            u[s] = root(p) if u is new else p
    w = hidden(w, hits)
    fell = {q: np.median([tall(b, *p) / tall(a, *p) for p in some['real']]) for q, a, b in (('merge', old, new), ('finished', old_f, new_f))}
    low = {q: sum(tall(b, *p) < .8 * tall(a, *p) for p in some['real']) for q, a, b in (('merge', old, new), ('finished', old_f, new_f))}
    print(which, {k: len(q) for k, q in some.items()}, 'of', int((held >= 0).sum()), 'lights that the shots hold among', len(held), '; the smear keeps, in the middle,', {k: round(float(q), 2) for k, q in fell.items()},
          ', under four fifths at', low, '; heights, finished and merge, tenths:', np.round(np.percentile(those, (10, 50, 90), 0), 1).tolist(), '; of the false ones, merge:', np.round(np.percentile(sizes['false'], (10, 50, 90)), 1).tolist(), '; of the hits', np.round(np.percentile(sizes['hit'], (10, 50, 90)), 1).tolist(), '; a step of the root is', round(ratio, 1), 'steps', flush=True)
    code = lambda u: np.uint16(np.clip(u, 0, 255) * 257 + .5)
    return w, dict(some), light(old), light(new), code(old_f), code(new_f)


def like(rv, f, i, j, c, new):
    """What the finish would make of a changed merge near one light, [13, 13] steps: the finished px and what a rising fit of the two pictures there says of the change."""
    s, q = np.s_[i - 25:i + 26, j - 25:j + 26, c], np.s_[i - 6:i + 7, j - 6:j + 7, c]
    x, y = np.sort(rv[s].ravel()), np.sort(f[s].ravel())
    up = lambda v: np.interp(v, x, y) + np.maximum(v - x[-1], 0) * 8
    return np.clip(f[q] + up(new) - up(rv[q]), 0, 255)


def mended(which):
    """The pair of 3d and 3e, 40 of each kind in one mend: (window, {kind: places}, old merge, mended one, the finished old picture, {place: how high its shot stands})."""
    w, v, o, _ = load(which)
    f = np.float32(o[..., :3]) / 257
    z, rv = lot(which, w, v, f), root(v)
    held, taken, some, shot = holds(z['a'], z['g']), [], collections.defaultdict(list), {}
    old, new, hits = rv.copy(), rv.copy(), {}
    free = lambda i, j: all(max(abs(i - s), abs(j - t)) >= 48 for s, t in taken)
    ri = np.hypot(*np.mgrid[-6:7, -6:7])
    fade = np.clip((4 - ri) / 1.5, 0, 1)
    level = lambda p: float(cv2.blur(np.ascontiguousarray(p), (3, 3))[5:8, 5:8].max())
    put = lambda kind, i, j, c: (taken.append((i, j)), some[kind].append((i, j, c)))
    kinds = ['gone', 'ring', 'brighter']
    for q in np.flatnonzero(held >= 0):
        i, j, c = (int(t) for t in z['real'][q])
        high = float(z['a'][q, held[q]])
        kind = next((k for k in kinds if len(some[k]) < FEW), None)
        if kind is None:
            break
        if not free(i, j) or kind == 'gone' and not .85 * high <= tall(rv, i, j, c) <= 1.3 * high:       # it counts only if it stands at .8 of its shot afterwards: so the old one has to
            continue
        s = np.s_[i - 6:i + 7, j - 6:j + 7, c]
        p = rv[s].copy()
        if kind == 'gone':
            new[s] = p - .9 * fade * np.maximum(p - np.median(p[RING]), 0)
        elif kind == 'ring':                                                    # the light as it is, and what lies round it from 2 px on nearly as bright
            new[s] = np.where(ri >= 2, np.maximum(p, np.median(p[RING]) + .8 * tall(rv, i, j, c)), p)
        else:                                                                   # 1.4 times the level of its shot, in the root of light, and the mend at the shot's
            true = level(root(w.planes[int(held[q])][s]))
            old[s], new[s] = (p * (1 + fade * (t * true / level(p) - 1)) for t in (1.45, 1.))
        put(kind, i, j, c)
        shot[i, j, c] = high
    calm = lambda i, j, c, most: free(i, j) and tall(f, i, j, c) < 6 and tall(rv, i, j, c) < most
    n = 0
    for q, (i, j, c) in enumerate(z['lit'].tolist()):
        fits = z['tall'][held >= 0]
        fits = fits[fits[:, 1] > 4 * z['b'][q].max()]
        k = 12 + q % (len(w.numbers) - 24)
        if len(some['false']) < FEW and len(fits) and calm(i, j, c, fits[:, 1].min() / 4):
            old[i, j:j + 1 + n % 2, c] += fits[(7 * n) % len(fits), 1]
            n += 1
            put('false', i, j, c)
        elif len(some['false']) == FEW and len(some['hit']) < FEW and max(z['b'][q, k - 1:k + 2]) < 3 * z['h'][q, k] and calm(i, j, c, 4 * z['h'][q, k]):
            old[i, j, c] += 8 * z['h'][q, k]
            hits.setdefault(k, []).append((i, j, c, float(8 * z['h'][q, k])))
            put('hit', i, j, c)
    done = f.copy()
    for kind in ('brighter', 'false', 'hit'):
        for i, j, c in some[kind]:
            s = np.s_[i - 6:i + 7, j - 6:j + 7, c]
            done[s] = like(rv, f, i, j, c, old[s])
    print(which, {k: len(q) for k, q in some.items()}, flush=True)
    return hidden(w, hits), dict(some), light(old), light(new), np.uint16(np.clip(done, 0, 255) * 257 + .5), shot


def given(which, how):
    """3d and 3e: what a mend gives back, by the whole of what `fold` does after its merge."""
    from bench import near
    w, some, old, new, done, shot = mended(which)
    laid, boxes = np.zeros(w.shape, np.float32), []
    for q in some.values():
        for i, j, _ in q:
            laid[i - 12:i + 13, j - 12:j + 13] = 1
            boxes.append(np.s_[i - 24:i + 25, j - 24:j + 25])
    near._part = lambda w, boxes: (w, np.s_[0:w.shape[0], 0:w.shape[1]])        # a part is opened from the disk anew, and would not have the hits
    for name, more in (('no finished picture', {}), ('with the finished picture', {'finished': done})):
        if more and (TAG == 'main' or how):
            continue
        if how:
            got, still = (old, laid * 0) if how == 'always' else (new, laid)
        else:
            if more:
                import bench
                more = {'finished': bench._finished(w, (done, w.where(0, 0)))}
            got, still, spared, *_ = near._spared(w, None, boxes, old, new, laid, True, **more)
        r = root(got)
        for kind, q in some.items():
            back = [p for p in q if still[p[:2]] < .5]
            print(f'  {name}: {kind:9s} {len(back)} of {len(q)} given back' + (f'; at four fifths of the shot and more {sum(tall(r, *p) >= .8 * shot[p] for p in back)}' if kind == 'gone' else ''), flush=True)


def seen(_, how):
    """3a and 3b: the 65 lights that main gives back in three windows, and which of them the bench asked gives back; with the old finished picture and without."""
    from bench import near
    file, total = OUT / 'the-65.json', collections.Counter()
    known, keep_ = json.loads(file.read_text()) if file.is_file() else {}, {}
    for which in ('one', 'two', 'three'):
        w, v, o, _ = load(which)
        with np.load(IN / f'mends-{which}-chosen.npz') as z:
            new, laid = z['light'], z['laid']
        x0, y0 = w.where(0, 0)
        if TAG == 'main':
            sure, *_ = near._took(w, v, new, laid)
            rows = []
            for s in sorted(sure, key=lambda s: s.plane):
                q = np.s_[s.y - y0 - 6:s.y - y0 + 7, s.x - x0 - 6:s.x - x0 + 7, COL.index(s.colour)]
                a, b, t = (root(u[q]) for u in (v, new, w.planes[w.numbers.index(s.plane)]))
                rows.append((s.x, s.y, s.colour, *(float(np.sqrt(((u - t)[R <= 5] ** 2).mean())) for u in (a, b))))
            keep_[which] = rows
            print(which, len(rows), flush=True)
            continue
        import bench
        for name, more in (('root', ()), ('steps', (bench._finished(w, (o, w.where(0, 0))),))):
            sure, *_ = near._took(w, v, new, laid, *more)
            for x, y, c, a, b in known[which]:
                back = any(np.hypot(s.x - x, s.y - y) <= 2 and s.colour == c for s in sure)
                for group, yes in (('all 65', True), ('the 11, mend nearer', a - b >= .25), ('the 16, old nearer', b - a >= .25), ('the 7, by over 1 step', b - a > 1)):
                    total[name, group] += back and yes
            total[name, 'not among the 65'] += sum(not any(np.hypot(s.x - x, s.y - y) <= 2 and s.colour == c for x, y, c, *_ in known[which]) for s in sure)
            total[name, 'of them one or two px'] += sum(getattr(s, 'small', False) for s in sure)
    if TAG == 'main':
        file.write_text(json.dumps(keep_))
    print({f'{a}: {b}': n for (a, b), n in total.items()})


def discs(_, how):
    """3f and 3g: which of the lights that a blind reader saw on discs of finished pictures `points.wanted` gives back, asked in the light's own colour; by its answers, by places, and the scarab's six."""
    import base64
    import importlib.util
    import zlib
    if how == 'always' or TAG == 'main':                                        # main has no rule for finished pictures, and the picture lane's rule A laid every one of them
        wanted = lambda *_: True
    else:
        from bench import points
        wanted = (lambda *_: False) if how == 'never' else points.wanted
    lane = HERE.parents[1] / 'quality-fixes-2026-12-18' / 'qf-mends2'
    spec = importlib.util.spec_from_file_location('second', lane / 'second-deck.py')
    deck = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(deck)
    left = pathlib.Path('G:/strehl-work/qf-mends2')
    key = json.loads(zlib.decompress(base64.b85decode((left / 'second-deck-key' / 'key.sealed').read_bytes())))
    said = {int(n): v.split(':')[0].strip().lower() for n, v in json.loads((lane / 'second-deck-answers.json').read_text('utf-8')).items()}
    eye = {c['of']: 'alike' if said[n] == 'alike' else c['left'] if said[n] == 'left' else deck.OTHER[c['left']] for n, c in enumerate(key['cards'], 1) if c['kind'] == 'asked'}
    count, back, places = collections.Counter(eye.values()), collections.Counter(), []
    for q, p in enumerate(deck.lights(left / 'trial-4')):
        shot, disc, mend = (u[..., COL.index(p['colour'])] for u in p['pictures'])
        gives = bool(wanted(disc, mend, shot))
        back[eye[q]] += gives
        place = next((s for s in places if np.hypot(s['x'] - p['x'], s['y'] - p['y']) <= 12), None)
        if place is None:
            places.append(place := {'x': p['x'], 'y': p['y'], 'gives': False})
        place['gives'] |= gives
        if eye[q] == 'disc' or gives:
            print('  ', p['x'], p['y'], p['colour'], 'read nearer:', eye[q], '; given back:', gives)
    print('the second deck, the light of the disc given back:', {k: f'{back[k]} of {n}' for k, n in count.items()}, '; at', sum(s['gives'] for s in places), 'of', len(places), 'places')
    s = pathlib.Path('G:/strehl-work/qf-review-mends2/out/s')
    a, b = (np.load(f'G:/strehl-work/qf-mends/out/finished-{n}.npy', mmap_mode='r') for n in ('both-3', 'both-4'))
    for x, y in SIX:
        d = next(d for d in json.loads((s / 'rows-final.json').read_text()) if (d['x'], d['y']) == (x, y))
        at, asked, gives = np.s_[y - 181 - 34:y - 181 + 35, x - 34:x + 35], 0, 0                 # the kept arrays begin at row 181 of the photograph
        old, new = (np.float32(v[at][..., :3]) / 257 for v in (a, b))
        shot = np.float32(np.load(s / f'fs-{d["plane"]}-{d["q"]}.npy')) / 257
        for i, j, c in np.argwhere((old >= cv2.dilate(old, np.ones((3, 3), np.uint8))) & (np.hypot(*np.mgrid[-34:35, -34:35]) <= d['r'])[..., None]):
            if np.abs(old - new)[i - 1:i + 2, j - 1:j + 2, c].max() > .5:
                asked += 1
                gives += bool(wanted(*(v[i - 12:i + 13, j - 12:j + 13, c] for v in (old, new, shot))))
        print(f'   the disc at {x},{y}: {gives} of {asked} lights in it given back')


def specks(_, how=None):
    """3h, and 2b on a real mend: the mend at 3176,1508 made anew, one turn on the graphics card, with places that `lost` gave; then what is laid, asked and compared takes its light."""
    import importlib
    from bench import fallen, fold, lost, nearer, render, sharpest
    case = importlib.import_module('lines-3')
    w, v = case.opened('three'), case.merge('three')
    if how == 'saved':                                                          # the light of the one fold that was allowed
        kept = np.load(OUT / 'specks.npz')
        return laid(w, kept['light'], kept['laid'])
    x0, y0 = w.where(0, 0)
    found = lost(w, at='grid', master=v, most=None)
    some = found.only(*(k for k, p in enumerate(found.places) if (p.x, p.y) in (case.MEND, *case.CUT['three'])))
    case.room()
    with render.held('tb-near3 line 3h', need=14):
        a = fold(w, case.ONE, inside=some, into=v, filled_by=w.build)
    print(a, flush=True)
    np.savez(OUT / 'specks.npz', light=a.light, laid=a.laid)
    spots = [(y - y0, x - x0, c) for x, y in case.SPECKS[:2] for c in range(3)]
    high, grain = stands(w, spots)
    planes = holds(high, grain)
    for (i, j, c), q, k in zip(spots, high, planes):
        shot = float(q[k]) if k >= 0 else float(q.max())
        old, new = (tall(root(np.asarray(u, np.float32)[i - 6:i + 7, j - 6:j + 7]), 6, 6, c) for u in (v, a.light))
        print(f'   {j + x0},{i + y0} {COL[c]}: before {old:.2f}, after {new:.2f}, its shot {shot:.2f}' + (f' in plane {w.numbers[k]}' if k >= 0 else ', and no shot holds it by the count\'s words') + f': {new / shot:.2f} of the shot', flush=True)
    print('taken, 2b:', nearer(a.before, a, a, shots=w).count, '|', repr(sharpest(w, at=a, into=a.before))[:120], '|', fallen(a.before, a, shots=w).counts, flush=True)
    laid(w, a.light, a.laid)


def picture():
    """The scarab's finished picture. A finish takes no answer before it has asked: so it asks, and is given the answers that the lane gave which finished this merge."""
    from bench import stack, through
    S = stack('G:/strehl-work/qf-scarabglints/mixed-final/master.tiff')
    try:
        return through('green-scarab-a2', on=S)
    except Exception as why:
        print(type(why).__name__, ': it asked about this merge, and is given the answers that its lane gave')
        return through('green-scarab-a2', on=S, **json.loads(pathlib.Path('G:/strehl-work/qf-scarabglints/final/answers.json').read_text('utf-8')))


def laid(w, light, mask):
    """The mended light goes into the finished picture by its mask."""
    t = picture()
    got = t.lay((w, light, mask), bare=True)
    print('laid:', got.codes.shape, '; the marks:', [m for m in got.marks if 'place' in m or 'bare' in m][:3])


def made(how, w, some, back):
    """The made answers: every light is named and real, or false, or nothing is named."""
    P = collections.namedtuple('P', 'x y colour before after says')
    say = (TRUE if back else REAL) if how == 'always' else (FALSE if back else BLUR)
    return [] if how == 'never' else [P(*w.where(i, j), COL[c], *((0, 9) if back else (9, 0)), say) for q in some.values() for i, j, c in q]


def tell(what, w, some, found, back):
    """What was said of each plant: every word that stands within 2.9 px of it in its colour, counted once each."""
    x0, y0 = w.where(0, 0)
    out = {}
    for kind, places in some.items():
        says = collections.Counter()
        for i, j, c in places:
            near = {p.says for p in found if np.hypot(p.x - x0 - j, p.y - y0 - i) <= 2.9 and p.colour == COL[c]}
            says.update(near or {'NOT NAMED'})
        out[kind] = dict(says)
        print(f'  {what}{", the other way round" if back else ""}: {kind:6s} of {len(places)}: {dict(says)}', flush=True)
    return out


def keep(name, found):
    (OUT / f'{name}-{TAG}.json').write_text(json.dumps([[p.x, p.y, p.colour, p.before, p.after, p.plane, p.shot, p.sure, p.long, p.says] for p in found]))


def beside(name, found):
    """Those that main did not name, and main's list."""
    P = collections.namedtuple('P', 'x y colour before after plane shot sure long says')
    main = [P(*q) for q in json.loads((OUT / f'{name}-main.json').read_text())]
    at = collections.defaultdict(list)
    for p in main:
        at[p.colour, p.x // 8, p.y // 8].append(p)
    has = lambda p: any((q.after < q.before) == (p.after < p.before) and np.hypot(p.x - q.x, p.y - q.y) <= 2.9 for a in (-1, 0, 1) for b in (-1, 0, 1) for q in at[p.colour, p.x // 8 + a, p.y // 8 + b])
    return main, [p for p in found if not has(p)]


def shares(found):
    down = [p for p in found if p.after < p.before]
    said = collections.Counter(p.says for p in found)
    return f'{len(found)} named, {len(down)} fell; {dict(said)}; of what fell open {sum("settle" in p.says for p in down)}'


DRAWN = {'three': 'G:/strehl-work/tb-near3/store/through/green-scarab-a2-af04061c57ee-8ccb7fcf3872d7', 'beetle': 'G:/strehl-work/qf-mends2/store/through/black-jewel-beetle-b-deep-2880e8cc6074-de78cbee'}


def held(which, _):
    """Line 7: of the lights of 1b and 1e, and of those of 3d and 3e, which stand on px that the finish holds: there its shot has them too."""
    own = np.load(pathlib.Path(DRAWN[which]) / 'drawn.npy', mmap_mode='r')
    w, some, *_ = plants(which)
    of = lambda w, q: [bool(own[p[0] + w.where(0, 0)[1], p[1] + w.where(0, 0)[0]]) for p in q]
    said = {(p[0], p[1], p[2]): p[9] for p in json.loads((OUT / f'plants-{which}-finished-on-{TAG}.json').read_text())}
    print(which, 'held px in the whole picture, share', round(float(np.asarray(own[::4, ::4]).mean()), 4), '; in the window', round(float(np.asarray(own[w.where(0, 0)[1]:, w.where(0, 0)[0]:][:w.shape[0], :w.shape[1]]).mean()), 4))
    for kind, q in some.items():
        yes, x0, y0 = of(w, q), *w.where(0, 0)
        words = {t: dict(collections.Counter(next((s for (x, y, c), s in said.items() if c == COL[p[2]] and np.hypot(x - x0 - p[1], y - y0 - p[0]) <= 2.9), 'NOT NAMED') for p, h in zip(q, yes) if h == t)) for t in (True, False)}
        print(f'  1b, 1e, finished: {kind} on held px {sum(yes)} of {len(q)}: {words[True]} ; elsewhere {words[False]}', flush=True)
    del some
    w, some, *_ = mended(which)
    print('  3d, 3e:', {kind: f'{sum(of(w, q))} of {len(q)} on held px' for kind, q in some.items()}, flush=True)


def main():
    what, which, how = (*sys.argv[1:], None)[:3]
    if what in ('plants', 'second'):
        w, some, old, new, old_f, new_f = globals()[what](which)
        for name, a, b, more in (('merges', old, new, {}), ('finished', old_f, new_f, dict(merges=(old, new), corner=w.where(0, 0)))):
            for back in (False, True):
                if how:
                    found = made(how, w, some, back)
                else:
                    from bench import fallen
                    turned = {**more, 'merges': (new, old)} if more and back else more
                    found = fallen(*((b, a) if back else (a, b)), shots=w, **turned).all
                    keep(f'{what}-{which}-{name}-{"back" if back else "on"}', found)
                tell(name, w, some, found, back)
    elif what in ('given', 'seen', 'discs', 'specks', 'held'):
        globals()[what](which, how)
    elif what == 'grain':
        from bench import fallen
        w, v, _, _ = load(which)
        rng, s = np.random.default_rng(3), np.mean([w._both(k)[1] for k in (40, 60, 80)], 0)
        g = np.sqrt(np.maximum(s, 0) / 3)[..., None] / (2 * root(v))
        a, b = (light(root(v) + g * rng.standard_normal(v.shape, np.float32)) for _ in 'ab')
        found = fallen(a, b, shots=w)
        keep(f'grain-{which}', found.all)
        print(which, 'grain alone:', shares(found.all), '; over', f'{found.moved:,} of {v.shape[0] * v.shape[1]:,} px', flush=True)
    elif what == 'smeared':                                                     # 1c: one real light, in two finished files of the picture lane, with the window that has its shots
        from bench import fallen
        a, b = (np.load(f'G:/strehl-work/qf-mends/out/finished-{n}.npy', mmap_mode='r')[5271 - 181 - 300:5271 - 181 + 301, 4068 - 300:4068 + 301, :3] for n in ('both-3', 'both-4'))
        for one in ('one', 'two', 'three'):
            w = load(one)[0]
            (x0, y0), (h, wide) = w.where(0, 0), w.shape
            if x0 + 40 < 4068 < x0 + wide - 40 and y0 + 40 < 5271 < y0 + h - 40:
                f = fallen(np.array(a), np.array(b), shots=w, corner=(4068 - 300, 5271 - 300))
                print(one, 'at 4068,5271:', [tuple(p) for p in f.all if np.hypot(p.x - 4068, p.y - 5271) <= 4] or 'NOT NAMED', '; of', len(f.all), 'in 601 px about it')
    elif what in ('own', 'mends'):
        from bench import fallen, sharpest
        parts = []
        if what == 'own':
            w, v, _, some = load(which)
            s = sharpest(w, at=some, into=v)
            parts.append((which, [w], v, s.light, {}))
        elif which == 'beetle':
            import tifffile
            w, v, o, _ = load(which)
            (x, y), (h, wide) = w.where(0, 0), w.shape
            t = np.array(tifffile.imread('G:/strehl-work/qf-mends2/trial-4/files/black-jewel-beetle-b-deep.tiff')[y:y + h, x:x + wide])
            parts.append((which, [w], o[..., :3], t[..., :3], dict(corner=(x, y))))
        else:                                                                   # the 195 mends as line D of the third round asked them: two finished pictures, with the merges under them
            some, under = [], []
            for one in ('one', 'two', 'three'):
                w, v, _, _ = load(one)
                with np.load(IN / f'mends-{one}-chosen.npz') as z:
                    under.append((v, z['light']))
                some.append(w)
            parts.append((which, some, *(np.load(IN / f'finished-{n}.npy', mmap_mode='r') for n in ('newer', 'candidate')), dict(merges=under, corner=(0, 181))))
        total = collections.Counter()
        for name, of, a, b, more in parts:
            f = fallen(a, b, shots=of if len(of) > 1 else of[0], **more)
            keep(f'{what}-{name}', f.all)
            print(what, name, TAG, shares(f.all), flush=True)
            total['fell'] += sum(p.after < p.before for p in f.all)
            if TAG == 'main' or not (OUT / f'{what}-{name}-main.json').is_file():
                continue
            old, only = beside(f'{what}-{name}', f.all)
            fell = lambda some: sum(p.after < p.before for p in some)
            total['main fell'] += fell(old)
            print('  main named', len(old), 'and fell', fell(old), '; only the new names', len(only), 'and fell', fell(only), dict(collections.Counter(p.says for p in only)))
            ids = {id(p) for p in only}
            bad = [p for p in f.all if p.says == FALSE]
            print('  false among those of main too:', sum(id(p) not in ids for p in bad), '(main', sum(p.says == FALSE for p in old), '); among the others', sum(id(p) in ids for p in bad), 'of', len(only))
            ask = [p for p in only if p.says == REAL]
            if ask:
                yes = np.zeros(len(ask), bool)
                for w in of:
                    (x0, y0), (h, wide) = w.where(0, 0), w.shape
                    mine = [n for n, p in enumerate(ask) if x0 + 6 <= p.x < x0 + wide - 6 and y0 + 6 <= p.y < y0 + h - 6]
                    if mine:
                        a_, g_ = stands(w, [(ask[n].y - y0, ask[n].x - x0, COL.index(ask[n].colour)) for n in mine])
                        yes[mine] |= holds(a_, g_) >= 0
                total['asked'] += len(ask)
                total['held'] += int(yes.sum())
                print('  fell and is real, only the new:', len(ask), ', the shot holds', int(yes.sum()), '; not:', [(p.x, p.y, p.colour, p.before, p.after, p.plane) for p, y in zip(ask, yes) if not y][:8], flush=True)
        print(which, dict(total))


if __name__ == '__main__':
    main()
