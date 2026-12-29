"""The black jewel beetle's lost places mended, from one kept window to the finished files, with no step by hand:

    python -B mends.py WINDOW OUT [A|B|C]  WINDOW: the folder of a kept window. OUT: a new folder; run again, it goes on where it stood

It holds the untouched window against the chosen merge, asks `lost` for the places, mends them all, lays them into the chosen finish, and takes out what the calls speak against, until they
speak against none. Where a mend dims a real light by over a fifth, the old light stays in a small disc and the mend stays round it. Then the lines of pass-lines.md are counted, and the files and the sheet are written. Nothing here is a place or a plane that a hand typed.

A, B and C are three rules for the discs that keep the old light. A, without a word: where the height of a real light over the ring round it falls by over a fifth.
B: only where the light itself falls by over a fifth too. C: only where it falls under four fifths of the old light and under four fifths of the finished shot's.

    python -B mends.py WINDOW NEW C after OUT      once the deck of OUT is read: each mend that the reader called farther is taken out whole, and the file is made again in NEW

Whatever is named and not settled by a rule gets a card of its own in the deck: the lights of line 3 where no disc was laid, those that only the ring's measure names, each disc, and each patch that lies farther from the shot in squares of 9 px.
And every mend has one card, at its middle."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
import json, os, pathlib, pickle, shutil, types                                                # noqa: E401,E402
G, HERE = 'G:/strehl-work/qf-mends2', pathlib.Path(__file__).resolve().parent
BENCH = os.environ.get('MENDS_BENCH', str(HERE.parents[2] / 'scripts'))         # this tree's own calls. The trial ran on the lane's, at 8f5dc1946
os.environ.update(BENCH_STORE=G + '/store', BENCH_HOME=G + '/store', BENCH_LOCKS=r'C:\strehl-scratch\impl\locks', BENCH_LANE='qf-mends2', LOCALAPPDATA=G + '/appdata', APPDATA=G + '/appdata',
                  TEMP=G + '/tmp', TMP=G + '/tmp', BENCH_PROGRAM='G:/strehl-work/help-run/bin/strehl-main-f09ec43b3.exe', STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2')
sys.path.insert(0, BENCH)
sys.dont_write_bytecode = True
import hashlib
import cv2                                                                      # noqa: E402
import numpy as np                                                              # noqa: E402
from bench import fallen, finish, fold, judge, lost, nearer, render, sheet, stack, through, window     # noqa: E402

FINISH, MASTER = 'black-jewel-beetle-b-deep', 'G:/strehl-work/qf-pitcard/whole/beetle-unset/master.tiff'
CHOSEN = 'G:/strehl-work/finals-2026-12-26/sternocera-b-deep.tiff'
RECIPE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}                # the chosen merge's switches: these act in the merge
AFTER = {'STREHL_GLINT_LAYER_RING': 'layer'}                                    # and this after it. STREHL_SITE_HITS=reject acts when a window is filled
NUMBERS = 'G:/strehl-work/qf-glintlines/work/beetle-finish.json'                # the whole picture's numbers, rebuilt: only for a window that has no finish.json
RIM, CELL, WORST, SOFT, SPECK, FLOOR = 256, 64, 120, 6, 8., 8.
REACH, FULL = 36, 12                                                          # the widest step of the finish's last row, a blur of sigma 9, to each side; the largest disc. The smallest is 2
RULE = (sys.argv[3:] or ['A'])[0] if pathlib.Path(sys.argv[0]).name == 'mends.py' else 'A'      # for the discs
if RULE not in ('A', 'B', 'C'):
    sys.exit('the rule for the discs is A, B or C')
FORMER = pathlib.Path(sys.argv[5]) if sys.argv[4:5] == ['after'] and RULE else None         # the run whose deck was read
RIM_LIGHT = 4222, 4125                                                          # the glint's rim into which the trial's mend put too much red: asked of a reader again, if a mend lies there again
EDGE = 500 - RIM                                                              # from where on `lost` judges, in the place that is opened


def card(what):
    if os.path.exists(r'C:\strehl-scratch\impl\locks\quiet.flag'):
        sys.exit(f'the quiet flag stands before: {what}. Nothing was started; run it again later')
    return render.held('qf-mends2 ' + what, need=14)


def opened(folder, off=RIM):
    """All that a kept window holds, less `off` px at each cut edge: finish refuses the outer 256 px, and no call opens the rest."""
    w = window(folder).wide
    (x, y, a, b), (W, H) = w._rect, w._size
    left, top, right, low = off * bool(x), off * bool(y), off * (x + a < W), off * (y + b < H)
    w._place = [x + left, y + top, a - left - right, b - top - low]
    return w


class Work:
    def __init__(self, folder, out):
        self.w, self.out = opened(folder), pathlib.Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.S = stack(MASTER)
        self.t = through(FINISH, on=self.S)
        own = (pathlib.Path(folder) / 'finish.json').is_file()
        old = {} if self.w.about.get('noise') else {'camera': 'ILCE-7CR:100'}
        self.fold_as = {'filled_by': self.w.build} | old
        self.finish_as = self.fold_as | ({} if own else {'measured': NUMBERS})
        self.record = {'window': {'build': self.w.build, 'its own numbers': own, 'place': [*self.w.where(0, 0), self.w.shape[1], self.w.shape[0]], 'planes': len(self.w.numbers)}}

    def kept(self, name, make):
        """What a step made, read again where it is there."""
        f = self.out / f'{name}.pkl'
        if not f.exists():
            made = make()
            f.with_suffix('.part').write_bytes(pickle.dumps(made))
            f.with_suffix('.part').rename(f)
        return pickle.loads(f.read_bytes())

    def merged(self, name, recipe=RECIPE, **more):
        def make():
            with card(f'fold {name}'):
                a = fold(self.w, recipe, **{n: v() if callable(v) else v for n, v in more.items()}, **self.fold_as)
            return {'light': np.asarray(a.light, np.float32), 'laid': getattr(a, 'laid', None), 'near': [tuple(n) for n in getattr(a, 'near', None) or ()], 'said': str(a),
                    'spared': [tuple(s) for s in getattr(a, 'spared', None) or ()], 'dimmed': [tuple(s) for s in getattr(a, 'dimmed', None) or ()]}
        return self.kept('fold-' + name, make)

    def finished(self, light):
        with card('finish'):
            return finish(self.w, AFTER, light=light, **self.finish_as)

    def part(self, picture):
        """A finished picture over the window's place, in steps of 255."""
        x0, y0 = self.w.where(0, 0)
        return np.asarray(picture.codes[y0:y0 + self.w.shape[0], x0:x0 + self.w.shape[1]], np.float32) / 257

    def holds(self, light):
        """Line 0: the cells in which this merge, finished, is not the chosen one: [(x, y)], and how many were asked."""
        x0, y0 = self.w.where(0, 0)
        h, wide = self.w.shape
        mine, its = self.finished(light).light, self.S.light[y0:y0 + h, x0:x0 + wide]
        bad, n, off = [], 0, []
        for i in range(EDGE, h - EDGE - CELL + 1, CELL):
            for j in range(EDGE, wide - EDGE - CELL + 1, CELL):
                a, b = (np.asarray(v[i:i + CELL, j:j + CELL], np.float64) for v in (mine, its))
                off.append(float(np.percentile(np.abs(a - b), 99)))
                n += 1
                if off[-1] > max(26 / 65535, .01 * b.mean()):
                    bad.append((x0 + j, y0 + i))
        return {'cells': n, 'not given back': bad, 'middle of 65535': round(float(np.median(off)) * 65535, 1), 'worst of 65535': round(max(off) * 65535, 1)}


def specks(w, near, base, light, laid, planes=None):
    """Hits of a single site that a mend brought: [(x, y, colour, plane, how high in noises, share of it in the mended merge)]. One colour of a px stands out of the 5 x 5 px round it in one plane;
    no other colour does by a quarter of that, and neither neighbour plane by .15 of it. A real point of light is there in its neighbours too, only softer."""
    x0, y0, out = *w.where(0, 0), {}
    parts, held = {}, {}
    for q, n in enumerate(near):
        for p in n[3]:
            parts.setdefault(p, []).append(q)
    for p in sorted(parts):
        k = w.numbers.index(p)
        held = {j: v for j, v in held.items() if j >= k - 1}
        for j in (k - 1, k, k + 1):
            if 0 <= j < len(w.numbers) and j not in held:
                v, spread = (np.array(u, np.float32) for u in w._both(j))
                held[j] = v - cv2.medianBlur(v, 5), np.sqrt(np.maximum(spread if spread.ndim == 3 else spread[..., None], 1e-6))
        for q in parts[p]:
            x, y, r = near[q][:3]
            c = np.s_[max(int(y - y0 - r - 18), 0):int(y - y0 + r + 19), max(int(x - x0 - r - 18), 0):int(x - x0 + r + 19)]
            up, noise = held[k][0][c], held[k][1][c]
            beside = np.max([cv2.dilate(held[j][0][c], np.ones((3, 3), np.uint8)) for j in (k - 1, k + 1) if j in held], 0)
            other = np.stack([np.max([up[..., o] for o in range(3) if o != one], 0) for one in range(3)], 2)
            top = (up > SPECK * noise) & (up == cv2.dilate(up, np.ones((3, 3), np.uint8))) & (beside < .15 * up) & (other < .25 * up) & (laid[c] > .5)[..., None]
            for i, j, one in np.argwhere(top):
                gain = float(light[c][i, j, one] - base[c][i, j, one]) / float(up[i, j, one])
                if gain > 1 / 3:
                    at = x0 + c[1].start + int(j), y0 + c[0].start + int(i), 'red green blue'.split()[one], p
                    out[at] = (*at, round(float(up[i, j, one] / noise[i, j, min(one, noise.shape[2] - 1)]), 1), round(gain, 2))
    return list(out.values())


def referee(k, base, near, sharp, off=0):
    """The sharp shot of each place, taken through the same finish: the window's part of the finished picture, in steps of 255, and which place each px belongs to."""
    w, (x0, y0) = k.w, k.w.where(0, 0)
    i, j = np.ogrid[:w.shape[0], :w.shape[1]]
    depth, who = np.full(w.shape, np.inf, np.float32), np.full(w.shape, -1, np.int16)
    for q, (x, y, r) in enumerate(n[:3] for n in near):
        d = np.float32(np.hypot(i + y0 - y, j + x0 - x) - r)
        who[(d < depth) & (d < 40)], depth = q, np.minimum(d, depth)
    light, by = base.copy(), {}
    for q, p in enumerate(sharp):
        if p is not None:
            at = w.numbers.index(p) + off
            by.setdefault(at if at < len(w.numbers) else at - 2 * off, []).append(q)
    for p, some in sorted(by.items()):
        m = np.isin(who, some)
        light[m] = w.planes[p][m]
    return k.part(k.t.lay((w, k.finished(light), np.float32(who >= 0)))), who


def inside(q, x, y, more=20):
    return np.hypot(q[0] - x, q[1] - y) <= q[2] + more


def height(v):
    ring = (cv2.blur(v, (11, 11)) * 121 - cv2.blur(v, (5, 5)) * 25) / 96
    return cv2.dilate(v, np.ones((3, 3), np.uint8)) - ring


def search(old, new):
    """Lights of one colour of a finished picture that stand lower by over a fifth: [(row, column, colour, height before, after)], FLOOR steps of 255 or more over the ring round them."""
    out = []
    for c in range(3):
        o, h, n = old[..., c], height(old[..., c]), height(new[..., c])
        for i, j in np.argwhere((o == cv2.dilate(o, np.ones((7, 7), np.uint8))) & (h > FLOOR) & (n < .8 * h) & (np.abs(old - new).max(-1) > 0)):
            out.append((int(i), int(j), c, float(h[i, j]), float(n[i, j])))
    return out


def left(shape, discs, x0, y0):
    """What a mend keeps once the discs are cut: 0 inside a disc, 1 from 3 px beyond it on."""
    keep = np.ones(shape, np.float32)
    i, j = np.ogrid[:shape[0], :shape[1]]
    for d in discs:
        keep = np.minimum(keep, np.clip((np.hypot(i + y0 - d['y'], j + x0 - d['x']) - d['r']) / 3, 0, 1).astype(np.float32))
    return keep


def mask(laid, discs, x0, y0):
    """How much of the mended light goes in at each px: soft at a mend's rim, and nothing in a disc."""
    return np.clip(1 - cv2.distanceTransform((laid <= 0).astype(np.uint8), cv2.DIST_L2, 5) / SOFT, 0, 1).astype(np.float32) * left(laid.shape, discs, x0, y0)


def real(old, new, h_shot):
    """Line 3: the lights that fell by over a fifth and that the finished shot has at four fifths."""
    return [v for v in search(old, new) if h_shot[v[2]][v[0], v[1]] >= .8 * v[3]]


def levels(v, *pictures):
    """How bright a light itself is in each picture: the highest of the 3 x 3 px round its place, in its colour."""
    b = np.s_[max(v[0] - 1, 0):v[0] + 2, max(v[1] - 1, 0):v[1] + 2, v[2]]
    return [float(p[b].max()) for p in pictures]


def soft_levels(v, *pictures):
    """The same as the review measured it: the highest mean of 3 x 3 px within 1 px of its place. One bright px alone does not carry it."""
    b = np.s_[max(v[0] - 3, 0):v[0] + 4, max(v[1] - 3, 0):v[1] + 4, v[2]]
    i, j = v[0] - b[0].start, v[1] - b[1].start
    return [float(cv2.blur(np.ascontiguousarray(p[b]), (3, 3))[max(i - 1, 0):i + 2, max(j - 1, 0):j + 2].max()) for p in pictures]


def wants(old, new, shot, v, rule=None):
    """Whether the rule keeps the old light at v = (row, column, colour, ...), a real light whose height fell."""
    rule = rule or RULE
    was, now, true = (soft_levels if rule == 'C' else levels)(v, old, new, shot)
    return {'A': True, 'B': now < .8 * was, 'C': now < .8 * was and now < .8 * true}[rule]


def darkened(old, new, shot):
    """Line 3 by the light itself: every light of the old picture, FLOOR steps or more over its ring, whose level is now under four fifths of the old one and of the shot's. Whether its height fell is not asked."""
    out, moved = [], (old != new).any(-1)
    for c in range(3):
        o = old[..., c]
        was, now, true = (cv2.dilate(cv2.blur(v[..., c], (3, 3)), np.ones((3, 3), np.uint8)) for v in (old, new, shot))
        m = (o == cv2.dilate(o, np.ones((7, 7), np.uint8))) & (height(o) > FLOOR) & moved & (now < .8 * was) & (now < .8 * true)
        out += [(int(i), int(j), c, float(was[i, j]), float(now[i, j]), float(true[i, j])) for i, j in np.argwhere(m)]
    return out


RING = np.hypot(*np.mgrid[-6:7, -6:7])
RING = ((RING < 1.3) / (RING < 1.3).sum() - ((RING > 2.8) & (RING < 5.6)) / ((RING > 2.8) & (RING < 5.6)).sum()).astype(np.float32)


def narrow(old, new, shot):
    """The falls of line 3 once more, over a narrower ring (2.8 to 5.6 px, the review's measure, floor 6 steps): a count beside the line, no line of its own."""
    out, top = [], lambda v: cv2.dilate(v, np.ones((3, 3), np.uint8))
    moved = (old != new).any(-1)
    for c in range(3):
        p, q, r = (cv2.filter2D(v[..., c], cv2.CV_32F, RING) for v in (old, new, shot))
        m = (p == top(p)) & (p >= 6) & (top(q) < .8 * p) & (top(r) >= .8 * p) & moved
        out += [(int(i), int(j), c, float(p[i, j]), float(top(q)[i, j])) for i, j in np.argwhere(m)]
    return out


def small(old, new, shot, x0, y0):
    """Faults that a mean over a whole place cannot see: the distance to the finished shot in squares of 9 px. Named: farther than before by 30 % and 4 steps."""
    far = [np.sqrt(np.maximum(cv2.blur(((v - shot) ** 2).mean(-1), (9, 9)), 0)) for v in (old, new)]
    moved = (old != new).any(-1)
    m = (far[1] > 1.3 * far[0]) & (far[1] - far[0] > 4) & moved
    n, at, box, mid = cv2.connectedComponentsWithStats(np.uint8(m))
    rows = [{'x': int(mid[i][0] + x0), 'y': int(mid[i][1] + y0), 'px': int(box[i, 4]), 'farther by': round(float((far[1] - far[0])[at == i].max()), 1)} for i in range(1, n)]
    return {'px farther': int(m.sum()), 'px nearer by as much': int(((far[0] > 1.3 * far[1]) & (far[0] - far[1] > 4) & moved).sum()), 'patches': sorted(rows, key=lambda r: -r['farther by'])}


def owner(mends, x, y):
    """Which mend a place belongs to, as in referee: the one whose rim it lies deepest in, or nearest to. None beyond the reach of the finish."""
    far = [np.hypot(m['x'] - x, m['y'] - y) - m['r'] for m in mends]
    q = int(np.argmin(far))
    return q if far[q] <= REACH + 16 else None                                  # a mend may end 16 px past its r


def by_ring(said, most=60, large=30):
    """The lights that only the ring names, for cards of their own: all, or where they are more than `most` the `large` that fell farthest and as many more by lot. And what was left out."""
    some = sorted(said['named by the ring alone'], key=lambda v: v[4] - v[3])
    if len(some) <= most:
        return some, {'named by the ring alone': len(some), 'without a card': 0}
    lot = np.random.default_rng(int(said['key'], 16))                           # the same again when the run goes on
    rest = some[large:]
    take = set(lot.permutation(len(rest))[:most - large].tolist())
    out = [v for q, v in enumerate(rest) if q not in take]
    return some[:large] + [v for q, v in enumerate(rest) if q in take], {'named by the ring alone': len(some), 'without a card': len(out), 'the largest fall among those, steps before and after': out[0]}


def to_ask(said):
    """The places that want a card of their own: [(x, y, why)]."""
    out = [(v[0], v[1], f'line 3 names it, {v[2]}') for v in said['line 3, lights darker themselves by over a fifth, and than the shot']]
    out += [(p['x'], p['y'], f"{p['px']} px farther from the shot by {p['farther by']}") for p in said['in squares of 9 px']['patches']]
    out += [(v[0], v[1], f'only the ring names it, {v[2]}, {v[3]} to {v[4]}, the shot {v[5]}') for v in by_ring(said)[0]]
    out += [(d['x'], d['y'], f"an old light is kept there, {d['colour']}") for d in said['discs']]
    if any(np.hypot(m['x'] - RIM_LIGHT[0], m['y'] - RIM_LIGHT[1]) <= m['r'] for m in said['mends']):
        out.append((*RIM_LIGHT, 'too red in the trial'))
    return out


def called_farther(former):
    """What the reader of a former run's deck called farther, and the mends of that run which are to go: whole, each once."""
    said, counts = json.loads((former / 'record.json').read_text('utf-8')), judge(former / 'deck' / 'record.json')
    if not counts.passed:
        sys.exit('the reader slipped at the hidden checks: this deck takes nothing out')
    rows = [q for q in counts.rows if q.get('new is') == 'farther']
    lost_ = [owner(said['mends'], q['x'], q['y']) for q in rows]
    if None in lost_:
        sys.exit('a card that was called farther lies at no mend: look at it by hand')
    return said, sorted(set(lost_)), [{'card at': [q['x'], q['y']], 'the reader': f"{q['said']}: {q['why']}", 'mend taken out whole': [said['mends'][m][c] for c in 'xyr']} for q, m in zip(rows, lost_)]


def judged(k, a, base, t1):
    n, f = nearer(base, a['light'], [m[:3] for m in a['near']], shots=k.w), fallen(k.t, t1, shots=k.w, merges=(base, a['light']))      # `a` as it is laid: its discs are cut
    keep = types.SimpleNamespace
    return (keep(places=n.places, count=n.count, controls=n.controls), keep(against=list(f.against), all=list(f.all), good=list(f.good), counts=f.counts, floor=f.floor),
            specks(k.w, a['near'], base, a['light'], a['laid']))


def main(folder, out):
    k = Work(folder, out)
    w, t, x0, y0 = k.w, k.t, *k.w.where(0, 0)
    said = k.record
    said['the finish gives the chosen file'] = bool(t.same)
    base = k.merged('base')
    said['line 0'] = k.kept('holds', lambda: k.holds(base['light']))
    said['line 0, must fail: no haze switch'] = k.kept('holds-not', lambda: k.holds(k.merged('plain', {})['light']))
    print(json.dumps({a: said[a] for a in said if 'line 0' in a})[:900], flush=True)
    grid = []

    def asked():                                                                # the answer of `lost` itself, which fold wants: asked once, and only when a fold is to be made
        grid[:] = grid or [lost(w, at='grid', master=base['light'], most=None)]
        return grid[0]
    listed = k.kept('lost', lambda: asked().places)
    bad = said['line 0']['not given back']
    touches = lambda p: any(a - p.r - 28 < p.x < a + CELL + p.r + 28 and b - p.r - 28 < p.y < b + CELL + p.r + 28 for a, b in bad)
    pick = [q for q, p in enumerate(listed) if not p.doubt]
    said['places'] = {'named': len(listed), 'in doubt': len(listed) - len(pick), 'left out for line 0': [[p.x, p.y, p.r] for p in (listed[q] for q in pick[:WORST]) if touches(p)]}
    pick = [q for q in pick[:WORST] if not touches(listed[q])]
    refused, hits = [], []
    if FORMER:                                                                  # start from the mends of the run that was read, less those that were called farther
        was, gone, told = called_farther(FORMER)
        stay = [m for q, m in enumerate(was['mends']) if q not in gone]
        pick = [q for q in pick if any(np.hypot(listed[q].x - m['x'], listed[q].y - m['y']) < 1 for m in stay)]
        if len(pick) != len(stay):
            raise RuntimeError(f'{len(stay)} mends are to stay and {len(pick)} were found again')
        said['taken out whole, for the reader called them farther'] = told
    for turn in range(9):
        key = hashlib.sha256(repr([listed[q][:3] for q in pick]).encode()).hexdigest()[:8]
        a = k.merged(f'mended-{key}', inside=lambda: asked().only(*pick), into=base['light'])
        if len(a['near']) != len(pick):
            raise RuntimeError(f'{len(pick)} places were asked and {len(a["near"])} came back')
        old, light, discs, t1 = k.part(t), a['light'], [], None
        names, done = 'red green blue'.split(), k.finished(light)
        planes = k.kept(f'planes-{key}', lambda: [one['plane'] for one in nearer(base['light'], light, [m[:3] for m in a['near']], shots=w).places])
        shot, who = k.kept(f'shot-{key}', lambda: referee(k, base['light'], a['near'], planes))
        h_shot, dim, spent = [height(shot[..., c]) for c in range(3)], 0, set()
        while True:                                                             # lay it in, see which real lights fell, keep the old light there, and again until none does
            soft = mask(a['laid'], discs, x0, y0)
            t1 = t.lay((w, done, soft))
            new, more = k.part(t1), []
            fell = [v for v in real(old, new, h_shot) if wants(old, new, shot, v)]
            if not [v for v in fell if v[:3] not in spent]:                     # the mend as it stands, with its discs, before the calls
                keep = left(a['laid'].shape, discs, x0, y0)
                held = dict(a, light=base['light'] + keep[..., None] * (light - base['light']), laid=a['laid'] * keep)
                n, f, s = k.kept(f'judged-{key}-' + hashlib.sha256(repr(discs).encode()).hexdigest()[:8], lambda: judged(k, held, base['light'], t1))
                for v in f.against:                                             # what `fallen` calls fallen and real, asked again in the finished files
                    if 'fell' in v.says:
                        c, d = names.index(v.colour), np.s_[max(v.y - y0 - 2, 0):v.y - y0 + 3, max(v.x - x0 - 2, 0):v.x - x0 + 3]
                        if new[d][..., c].max() < .8 * old[d][..., c].max():
                            i, j = np.unravel_index(int(old[d][..., c].argmax()), old[d].shape[:2])
                            more.append((int(i) + d[0].start, int(j) + d[1].start, c, float(v.before), float(v.after)))
            more = [v for v in more if wants(old, new, shot, v)]
            for i, j, c, was, now in fell + more:
                d = next((d for d in discs if d['colour'] == names[c] and np.hypot(d['x'] - x0 - j, d['y'] - y0 - i) <= 2), None)
                if d is None:
                    discs.append({'x': int(x0 + j), 'y': int(y0 + i), 'r': 2, 'colour': names[c], 'before': round(was, 1), 'after the mend': round(now, 1),
                                  'in the shot': round(float(h_shot[c][i, j]), 1), 'by': 'fallen' if (i, j, c, was, now) in more else 'the search'})
                elif d['r'] < FULL:
                    d['r'] = min(d['r'] + 2, FULL)
                else:
                    spent.add((i, j, c))
            print('  discs', len(discs), 'real lights that fell', len(fell), 'by fallen', len(more), flush=True)
            if not [v for v in fell + more if v[:3] not in spent]:
                break
        why, qs = {}, []
        for q, p in enumerate(a['near']):
            m = (who == q) & (a['laid'] > .5)
            rms = lambda v: float(np.sqrt(((v - shot)[m] ** 2).mean())) if m.sum() > 100 else float('nan')
            qs.append(round(rms(new) / max(rms(old), 1e-6), 3))
            if not qs[-1] < .9:
                why.setdefault(q, []).append(f'not nearer the shot that went through the same finish: q {qs[-1]}')
        confirmed = []
        for v in f.against:                                                     # what `fallen` speaks against, asked again in the finished files
            c, d = 'red green blue'.split().index(v.colour), np.s_[max(v.y - y0 - 2, 0):v.y - y0 + 3, max(v.x - x0 - 2, 0):v.x - x0 + 3]
            was, now, true = (float(u[d][..., c].max()) for u in (old, new, shot))
            if (now < .8 * was) if 'fell' in v.says else abs(true - now) > abs(true - was):
                confirmed += [v] if 'fell' not in v.says or (v.y - y0, v.x - x0, c) in spent else []       # a real light that fell has its disc
        for q, p in enumerate(a['near']):
            told = [f'fallen: {v.colour} at {v.x}, {v.y} {v.says}, {v.before:.0f} to {v.after:.0f}' for v in confirmed if inside(p, v.x, v.y)] + [
                f'a hit of one site at {v[0]}, {v[1]}, {v[2]}, plane {v[3]}' for v in s if inside(p, v[0], v[1], 0)]
            if told:
                why.setdefault(q, []).extend(told)
        low = real(old, new, h_shot)
        for i, j, c, was, now in (v for v in low if wants(old, new, shot, v)):                    # no disc was large enough
            dim += 1
            why.setdefault(int(max(who[i, j], 0)), []).append(f'a real light falls: {names[c]} at {x0 + j}, {y0 + i}, {was:.0f} to {now:.0f}, the shot {h_shot[c][i, j]:.0f}')
        hits += [{'turn': turn, 'x': v[0], 'y': v[1], 'colour': v[2], 'plane': v[3], 'noises': v[4], 'share of it in the merge': v[5]} for v in s]       # each takes its mend out
        why = {q: v for q, v in why.items() if v}
        print(turn, len(pick), 'places; in the merge', n.count, n.controls, 'middle q', round(float(np.nanmedian(qs)), 3), f.counts, 'confirmed', len(confirmed), 'hits', len(s), 'discs', len(discs), 'real lights that fell', dim, 'refused now', len(why), flush=True)
        refused += [{'place': [round(v) for v in a['near'][q][:3]], 'turn': turn, 'why': v} for q, v in why.items()]
        if not why or len(why) == len(pick):
            break
        pick = [q for at, q in enumerate(pick) if at not in why]
    near_ring = narrow(old, new, shot)
    said |= {'key': key, 'the rule for discs': RULE, 'hits of one site found in a mend': hits, 'discs': discs,
             'line 3, lights darker themselves by over a fifth, and than the shot': [[int(x0 + j), int(y0 + i), names[c], round(p, 1), round(q, 1), round(r, 1)] for i, j, c, p, q, r in darkened(old, new, shot)],
             'beside it, real lights lower by over a fifth over the ring': len(low), 'of them lower themselves': sum(wants(old, new, shot, v, 'B') for v in low),
             'the ring of line 3': '5 x 5 to 11 x 11 px', 'the same over a ring of 2.8 to 5.6 px, not a line': len(near_ring), 'of those lower themselves': sum(wants(old, new, shot, v, 'B') for v in near_ring),
             'in squares of 9 px': small(old, new, shot, x0, y0), 'its floor, steps of 255': FLOOR, 'planes': planes, 'mends': [{'x': p[0], 'y': p[1], 'r': p[2], 'planes': list(p[3]), 'sharp': p[4], 'kept before': round(float(listed[q].kept), 2), 'q': qs[pick.index(q)], 'q in the merge': one.get('q'), 'shot': one.get('plane'), 'cut': p[6] if len(p) > 6 else ''}
                       for q, p, one in zip(pick, a['near'], n.places)], 'refused': refused, 'nearer': [n.count, n.controls], 'spoken against by fallen and not confirmed': len(f.against) - len(confirmed), 'fallen': [f.counts, f.floor],
             'fell or was added, not settled by the shots': [[v.x, v.y, v.colour, v.before, v.after, v.says] for v in f.all if v not in f.against and v not in f.good],
             'the mend past r that lay(.., a.near) would cut': int(((a['laid'] > .5) & ~np.any([np.hypot(*(np.ogrid[:w.shape[0], :w.shape[1]][c] + o - p[1 - c] for c, o in ((0, y0), (1, x0)))) <= p[2]
                                                                                             for p in a['near']], 0)).sum())}
    dark = {(v[0], v[1], v[2]) for v in said['line 3, lights darker themselves by over a fifth, and than the shot']}
    said['named by the ring alone'] = [[int(x0 + j), int(y0 + i), names[c], round(p, 1), round(q, 1), round(float(h_shot[c][i, j]), 1)] for i, j, c, p, q in low if (int(x0 + j), int(y0 + i), names[c]) not in dark]
    said['cards of their own'], said['lights that only the ring names'] = to_ask(said), by_ring(said)[1]
    trial = json.loads((pathlib.Path(__file__).with_name('mends.json')).read_text('utf-8'))['mends']      # the mends of the trial, as they stand beside this script
    gone = [[p['x'], p['y'], p['r']] for p in trial if not any(np.hypot(p['x'] - m['x'], p['y'] - m['y']) <= 8 for m in said['mends'])]
    said['mends of the trial that come back within 8 px'] = {'of': len(trial), 'back': len(trial) - len(gone), 'not': gone}
    (k.out / 'record.json').write_text(json.dumps(said, indent=1, default=float), 'utf-8')
    return k, a, soft, t1, said


class Planted:
    """The window with spots of one px put into single planes, to see that `specks` finds them."""

    def __init__(self, w, spots):
        self.w, self.numbers, self.where, self.spots = w, w.numbers, w.where, spots

    def _both(self, k):
        v, spread = self.w._both(k)
        v = np.array(v, np.float32)
        for i, j, c, p, high in self.spots:
            if self.numbers[k] == p:
                v[i, j, c] += high
        return v, spread


def controls(k, a, base, soft, t1):
    """What must fail, and what must be found."""
    w, t, said, lot = k.w, k.t, {}, np.random.default_rng(20261228)
    places = [n[:3] for n in a['near']]
    last = w.numbers[-1]
    off = [(*n[:3], n[4] + 12 if n[4] + 12 <= last - 1 else n[4] - 12) for n in a['near']]
    far = k.merged('twelve-away-' + hashlib.sha256(repr(off).encode()).hexdigest()[:8], inside=off, into=base['light'])
    n = nearer(base['light'], far['light'], places, shots=w)                      # in the merge, as the mends themselves are asked
    said['planes twelve away: nearer'] = n.count
    x0, y0 = w.where(0, 0)
    spots, light = [], a['light'].copy()
    for q in lot.permutation(len(a['near']))[:20]:
        x, y, r, planes = a['near'][q][:4]
        i, j = np.argwhere(a['laid'][int(y - y0 - r * .6):int(y - y0 + r * .6), int(x - x0 - r * .6):int(x - x0 + r * .6)] > .9)[lot.integers(0, 40)] + (int(y - y0 - r * .6), int(x - x0 - r * .6))
        p, c = planes[lot.integers(len(planes))], int(lot.integers(3))
        high = float(max(v[max(i - 1, 0):i + 2, max(j - 1, 0):j + 2, c].max() for m in (-1, 0, 1) if 0 <= w.numbers.index(p) + m < len(w.numbers) for v in [w.planes[w.numbers.index(p) + m]])) + 200
        spots.append((int(i), int(j), c, p, high))
        light[i, j, c] += high / 2
    found = {(s[1] - y0, s[0] - x0) for s in specks(Planted(w, spots), a['near'], base['light'], light, a['laid'])}
    said['specks of one plane planted and found'] = [len(spots), sum((s[0], s[1]) in found for s in spots)]
    b, h, wiped = np.array(t1.at(x0 + w.shape[1] // 2, y0 + w.shape[0] // 2, 2 * (min(w.shape) // 2 - 260))), 5, []
    corner = (x0 + w.shape[1] // 2 - b.shape[1] // 2, y0 + w.shape[0] // 2 - b.shape[0] // 2)
    old, on = b.copy(), a['laid'][corner[1] - y0:corner[1] - y0 + b.shape[0], corner[0] - x0:corner[0] - x0 + b.shape[1]] > .9
    g = b[..., 1].astype(np.float32) / 257
    ring = cv2.blur(g, (11, 11)) * 121 - cv2.blur(g, (5, 5)) * 25
    tops = np.argwhere((g == cv2.dilate(g, np.ones((7, 7), np.uint8))) & (g - ring / 96 > 15) & on)
    for i, j in lot.permutation(tops):
        if len(wiped) < 20 and all(abs(i - p) + abs(j - q) > 40 for p, q in wiped) and min(i, j) > 20 and i < b.shape[0] - 20 and j < b.shape[1] - 20:
            c = np.s_[i - h:i + h + 1, j - h:j + h + 1]
            rim = np.concatenate([b[c][0], b[c][-1], b[c][:, 0], b[c][:, -1]])
            b[c] = np.median(rim, 0)
            wiped.append((i, j))
    f = fallen(old, b, shots=w, corner=corner)
    near_ = lambda v: any(abs(v.x - corner[0] - j) <= 3 and abs(v.y - corner[1] - i) <= 3 for i, j in wiped)
    said['lights wiped'] = {'planted': len(wiped), 'named': sum(any(abs(v.x - corner[0] - j) <= 3 and abs(v.y - corner[1] - i) <= 3 for v in f.all) for i, j in wiped),
                            'called real': len({(v.x // 8, v.y // 8) for v in f.against if near_(v)})}
    return said


def counts(k, a, soft, t1):
    """Lines 2 and 4, on the finished px."""
    w, t, (x0, y0) = k.w, k.t, k.w.where(0, 0)
    old, new = t.codes, t1.codes
    H, W = old.shape[:2]
    moved, lit, dark = np.zeros((H, W), bool), 0, 0
    for y in range(0, H, 512):
        p, q = np.asarray(old[y:y + 512]), np.asarray(new[y:y + 512])
        moved[y:y + 512] = (p != q).any(-1)
        lit += int(((p == 0).all(-1) & (q > 0).any(-1)).sum())
        dark += int(((q == 0).all(-1) & (p > 0).any(-1)).sum())
    def far(changed, laid):
        off = np.ones((H, W), np.uint8)
        off[y0:y0 + w.shape[0], x0:x0 + w.shape[1]] = laid <= 0
        return cv2.distanceTransform(off, cv2.DIST_C, 3)[changed]
    d = far(moved, a['laid'])
    # must fail: a spot of 3 px, 60 px off every mend, that the count is not told of
    off = cv2.distanceTransform((a['laid'] <= 0).astype(np.uint8), cv2.DIST_C, 3)
    own = k.merged('base')['light'].max(-1)
    own[(off < 60) | (off > 80)] = 0
    own[:40], own[-40:], own[:, :40], own[:, -40:] = 0, 0, 0, 0
    i, j = (int(v) for v in np.unravel_index(own.argmax(), own.shape))
    spot = np.float32(np.hypot(*(np.ogrid[:w.shape[0], :w.shape[1]][c] - (i, j)[c] for c in (0, 1))) <= 3)
    alone = np.asarray(t.lay((w, k.finished(k.merged('base')['light'] * .5), spot)).codes[y0:y0 + w.shape[0], x0:x0 + w.shape[1]])
    more = np.zeros((H, W), bool)
    more[y0:y0 + w.shape[0], x0:x0 + w.shape[1]] = (alone != np.asarray(old[y0:y0 + w.shape[0], x0:x0 + w.shape[1]])).any(-1)
    return {'px that moved': int(moved.sum()), 'ground px lit': lit, 'newly black': dark, "the reach of the finish, px to each side, by its definition": REACH,
            'farthest px that moved from a mend': round(float(d.max()), 1), 'px beyond that reach': int((d > REACH).sum()), 'must fail: px beyond it with a spot 60 px off': int((far(moved | more, a['laid']) > REACH).sum()),
            'program': hashlib.sha256(open(os.environ['BENCH_PROGRAM'], 'rb').read()).hexdigest()[:12]}


def pictures(k, a, t1, said):
    """Lines 1, 5 and 6: every mend at 3 times, the files, the sheet, and the blind deck with its key put away."""
    w, t, out = k.w, k.t, k.out
    order = sorted(said['mends'], key=lambda m: m['kept before'])
    shot = pickle.loads((out / f"shot-{said['key']}.pkl").read_bytes())[0]
    x0, y0 = w.where(0, 0)
    old, new = k.part(t), k.part(t1)
    tiles = []
    for m in order:                                                             # the shot through the finish, the chosen file, the mended one: 80 px, 3 times
        c = np.s_[int(m['y'] - y0) - 40:int(m['y'] - y0) + 40, int(m['x'] - x0) - 40:int(m['x'] - x0) + 40]
        row = np.hstack([np.pad(np.uint8(np.clip(v[c], 0, 255)).repeat(3, 0).repeat(3, 1), ((13, 2), (1, 1), (0, 0))) for v in (shot, old, new)])
        cv2.putText(row, f"{m['x']:.0f},{m['y']:.0f} r {m['r']:.0f}  planes {m['planes'][0]}-{m['planes'][-1]}  q {m['q']:.2f} | shot, chosen, mended", (3, 10), 0, .38, (255,) * 3, 1, cv2.LINE_AA)
        tiles.append(row)
    for page in range(0, len(tiles), 14):
        some = tiles[page:page + 14] + [np.zeros_like(tiles[0])] * (len(tiles[page:page + 14]) % 2)
        cv2.imwrite(str(out / f'every-mend-{page // 14 + 1}.png'), np.vstack([np.hstack(some[i:i + 2]) for i in range(0, len(some), 2)])[..., ::-1])
    if not (out / 'files').exists():
        t1.files(out / 'files')
    apart = []
    for m in order:                                                             # overlapping places show one pit many times
        if len(apart) < 10 and all(np.hypot(m['x'] - q['x'], m['y'] - q['y']) > 160 for q in apart):
            apart.append(m)
    if not (out / 'for-the-owner.png').exists():
        sheet(out / 'for-the-owner.png', {'chosen on 26 December': CHOSEN, 'worst lost places mended': out / f'files/{FINISH}.tiff'}, [(f"{m['x']:.0f}, {m['y']:.0f}", (m['x'], m['y'])) for m in apart], size=200,
              head=['The black jewel beetle, its worst lost places mended' + ('' if said['window']['its own numbers'] else ': a TRIAL'),
                    'For this photograph only. Not placed.' if said['window']['its own numbers'] else 'Not to be placed. The kept shots were filled by an older program, so this shows the method and not a new picture.',
                    f"{len(order)} places are mended. These are the ten that had lost the most, none twice. Drawn 3 times as large."])
    own = said['cards of their own']
    if FORMER:                                                                  # after a read deck only what is newly named is asked
        read = [(q['x'], q['y']) for q in judge(FORMER / 'deck' / 'record.json').rows]
        read += [tuple(v[:2]) for v in json.loads((FORMER / 'record.json').read_text('utf-8'))['named by the ring alone']]      # also those that the lot left out there: they are not new
        own = [p for p in own if all(np.hypot(p[0] - x, p[1] - y) > 8 for x, y in read)]
        print('newly named after the taking out:', own, flush=True)
    if not (out / 'deck').exists() and (own or not FORMER):
        some = [] if FORMER else order                                          # one card for every mend, at its middle
        d = judge(out / 'deck', {'chosen': t, 'mended': t1}, shots=w, picked=[('a mended place', at) for at in dict.fromkeys([(m['x'], m['y']) for m in some] + [tuple(p[:2]) for p in own])],      # one word for all: a card does not say why it is asked
                  animal=cv2.imread(str(HERE.parents[2] / 'finishes' / FINISH / 'chosen/shown.png'), 0) > 127,
                  many={'by lot': 0, 'largest': 6 * (not FORMER), 'flat dark': 0, 'the ground': 0, 'outside': 0}, checks=3, mb=60)       # over a hundred cards weigh more than a telephone is meant to get
        (out / 'deck-key').mkdir()
        (out / 'deck/key.sealed').rename(out / 'deck-key/key.sealed')           # not where the reader works; back for d.read
        print(d.cards, 'cards,', len(own), 'of them named; the key', hashlib.sha256((out / 'deck-key/key.sealed').read_bytes()).hexdigest(), flush=True)


if __name__ == '__main__':
    if FORMER:                                                                  # what does not hang on the mends is not made twice
        pathlib.Path(sys.argv[2]).mkdir(parents=True, exist_ok=True)
        for name in ('holds', 'holds-not', 'lost', 'fold-base', 'fold-plain'):
            if (FORMER / f'{name}.pkl').exists() and not (pathlib.Path(sys.argv[2]) / f'{name}.pkl').exists():
                shutil.copyfile(FORMER / f'{name}.pkl', pathlib.Path(sys.argv[2]) / f'{name}.pkl')
    k, a, soft, t1, said = main(*sys.argv[1:3])
    said['lines 2 and 4'] = k.kept('counts-' + said['key'], lambda: counts(k, a, soft, t1))
    said['controls'] = k.kept('controls-' + said['key'], lambda: controls(k, a, k.merged('base'), soft, t1))
    (k.out / 'record.json').write_text(json.dumps(said, indent=1, default=float), 'utf-8')
    pictures(k, a, t1, said)
    print(json.dumps({q: said[q] for q in ('lines 2 and 4', 'controls', 'nearer', 'the mend past r that lay(.., a.near) would cut')}, default=float), flush=True)
