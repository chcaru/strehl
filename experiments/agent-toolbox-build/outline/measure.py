"""The measurements of this lane, one a run. `python measure.py outline NAME ARM`, `python measure.py list`, `python measure.py plant SEED`.

outline  done-line 1: the call's outline against the chosen one. NAME is scarab or beetle, ARM is master or finished.
list     done-line 2, before a reader: which entries of butterfly-list.md lie outside the outline.
plant    done-line 3: 24 crumbs and 24 glints by lot on the butterfly's finished picture; `made` in place of SEED on the made one.
near     crumbs by their distance from the animal, 8 to 64 px, between hairs and on the animal: `python measure.py near SEED butterfly|scarab`,
         after `list` or `outline scarab finished`. The reader's plants, written again.
covers   done-line 4: `python measure.py covers SEED`, after `list`, `plant 1` and `outline NAME finished`.

asked    which call the search names for the questions of questions.txt. Reads no picture.
faults   the two real faults of a newer finish of the beetle: a green patch and pink grains.

It reads finished pictures and masters, and writes only under OUT, which OUTLINE_OUT names. `outline NAME master` also says how much is still
out of each bite of bites.json: the places where the first draft cut into skin, as the reader found them."""
import os

for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ[k] = '4'
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard

memguard.limit(4)                                   # it holds the picture, its plants and the outline at once
import json
import pathlib
import re

import cv2
import numpy as np
import tifffile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from bench import cover, crumbs, outline, pieces
from bench.outline import disc, g
from bench.photograph import opened
from bench.rows import GROWN, PIECE, SHOWN

WORK = pathlib.Path('G:/strehl-work')
OUT = pathlib.Path(os.environ.get('OUTLINE_OUT', WORK / 'tb-outline/measured-2'))
ANIMALS = {'scarab': (WORK / 'qf-c27/masters/green-scarab/ring-floor-hits/master.tiff', WORK / 'finals-2026-12-26/green-scarab-a2.tif',
                      'green-scarab-a2', (-44, 181), 15),
           'beetle': (WORK / 'qf-c27/masters/black-jewel-beetle/ring-floor-hits/master.tiff', WORK / 'finals-2026-12-26/sternocera-b-deep.tiff',
                      'black-jewel-beetle-b-deep', (0, 0), 25)}
BUTTERFLY = WORK / 'tb4-trial-butterfly/v-velvet.tiff'


def wide(m, d):
    return cv2.dilate(m, disc(d))


def on_line_1(name, arm):
    master, finished, finish, (dx, dy), may = ANIMALS[name]
    chosen = ROOT / 'finishes' / finish / 'chosen'
    out, shown = (cv2.imread(str(chosen / f'{n}.png'), cv2.IMREAD_UNCHANGED) for n in ('outline', 'shown'))
    if arm == 'master':
        o, (dx, dy) = outline(np.rot90(tifffile.memmap(master, mode='r'), 1)), (0, 0)
    else:
        o = outline(finished)
    H, W = out.shape

    def laid(a):                                    # from the picture's own pixels to the master's
        m = np.float32([[1, 0, dx], [0, 1, dy]])
        return cv2.warpAffine(a, m, (W, H), flags=cv2.INTER_NEAREST)
    a, named = laid(o.alpha), np.zeros((H, W), np.uint8)
    for u in o.unsure:
        on = u._on.astype(np.uint8).repeat(u._step, 0).repeat(u._step, 1)
        x, y = u.box[0] + dx, u.box[1] + dy
        v = named[max(y, 0):y + on.shape[0], max(x, 0):x + on.shape[1]]
        v |= on[max(-y, 0):, max(-x, 0):][:v.shape[0], :v.shape[1]]
    named = wide(named, 1)
    rows = []
    for kind, d in (('beyond', (a > SHOWN) & (wide(out, GROWN) <= SHOWN)), ('missing', (shown > 0) & (wide(a, GROWN) <= SHOWN))):
        p = pieces(d.astype(np.uint8) * 255, line=1)
        touched = set(np.unique(p._labels[(named > 0) & d]).tolist())
        rows += [dict(kind=kind, x=q['x'], y=q['y'], px=q['px'], named=q['label'] in touched) for q in p.rows if q['px'] >= PIECE]
        del p
    rows.sort(key=lambda r: -r['px'])
    edge = (wide(out, 1) > SHOWN) & (out <= SHOWN)
    own = ((wide(a, 1) > SHOWN) & (a <= SHOWN)).astype(np.uint8)
    gives = {'animal': name, 'arm': arm, 'pieces beyond': sum(r['kind'] == 'beyond' for r in rows),
             'pieces missing': sum(r['kind'] == 'missing' for r in rows), 'px in them': sum(r['px'] for r in rows),
             'of them not named': sum(not r['named'] for r in rows), 'places named': len(o.unsure), 'may name': may,
             'share of the chosen edge within 2 px of the call\'s, %': round(100 * float(wide(own, 2)[edge].mean()), 1),
             'within 5 px, %': round(100 * float(wide(own, 5)[edge].mean()), 1),
             'share of the picture, chosen and found, %': [round(100 * float((v > SHOWN).mean()), 2) for v in (out, a)]}
    if arm == 'master':
        gone, left = (shown > 0) & (wide(a, GROWN) <= SHOWN), []
        for b in json.loads((HERE / 'bites.json').read_text('utf-8'))[name]:
            x, y, w, h = b['box']
            left.append((b['x'], b['y'], b['px'], int(gone[y:y + h, x:x + w].sum())))
        gives |= {'bites that the first draft left': len(left), 'of them over a quarter still out': sum(v[3] > .25 * v[2] for v in left),
                  'px in them, then and now': [sum(v[2] for v in left), sum(v[3] for v in left)], 'bites': left}
    gives['line'] = 'PASSED' if not gives['of them not named'] and len(o.unsure) <= may else 'FAILED'
    keep(f'line-1-{name}-{arm}', gives | {'pieces': rows})
    np.save(OUT / f'{name}-{arm}.npy', o.body)


def on_line_2():
    o = outline(BUTTERFLY)
    print(o)
    text = (HERE / 'butterfly-list.md').read_text('utf-8')
    places = [(int(n), int(x), int(y)) for n, x, y in re.findall(r'^\| (\d+) \|[^|]*\| (\d+),(\d+) \|', text, re.M)]
    off = cv2.distanceTransform(1 - o.body, cv2.DIST_L2, 5)
    far = [(n, x, y, round(float(off[min(y, o.size[1] - 1), min(x, o.size[0] - 1)]), 1)) for n, x, y in places]
    keep('line-2', {'entries': len(places), 'places outside the outline': [f for f in far if f[3] > 0]})
    np.save(OUT / 'butterfly.npy', o.body)


def on_line_3(seed, apart=45):
    """Everything by lot, and the lot written down. A crumb lies at least `apart` px from the animal, for the page says that what comes
    nearer than 40 px may be a hair; and 24 px from another plant."""
    made = seed == 'made'
    r = np.random.default_rng(27 if made else int(seed))
    if made:
        from bench.small import light
        a = np.clip(light() * 3 - .002, 0, 1)
        a = np.where(a <= .0031308, 12.92 * a, 1.055 * a ** (1 / 2.4) - .055)
        a[a.max(2) < 6 / 255] = 0
        a = (cv2.resize(np.pad(a, ((300, 300), (900, 900), (0, 0))), None, fx=1, fy=1) * 65535).astype(np.uint16)
    else:
        a = np.array(tifffile.memmap(BUTTERFLY, mode='r'))
    H, W = a.shape[:2]
    before = outline(a)
    there = crumbs(None, animal=before)
    print('before the plants:', len(there), 'crumbs,', int(((a.max(2) > 0) & (before.body == 0)).sum()), 'px of the ground lit')
    off = cv2.distanceTransform(1 - before.body, cv2.DIST_L2, 5)
    busy = there.mask
    body = before.body
    thin = body & (1 - cv2.morphologyEx(body, cv2.MORPH_OPEN, disc(12)))
    core = cv2.erode(body, disc(25))
    edge = body & (1 - cv2.erode(body, disc(1)))
    edge &= 1 - wide(thin, 3)
    lot, used = [], np.zeros((H, W), np.uint8)

    def light_of():
        return int(r.integers(16, 201))

    def lay(m, code, colour):
        x, y, w, h = cv2.boundingRect(m)
        c = np.s_[max(y - 4, 0):y + h + 4, max(x - 4, 0):x + w + 4]
        soft = np.minimum(g(m[c].astype(np.float32), .7), 1)[..., None]
        a[c] = np.maximum(a[c], (soft * code * 257 * colour).astype(np.uint16))

    def tint():
        c = r.uniform(.7, 1, 3)
        return c / c.max()

    def place(where, margin):
        ys, xs = where
        for _ in range(10000):
            i = int(r.integers(len(ys)))
            y, x = int(ys[i]), int(xs[i])
            if 0 < x < W - 1 and 0 < y < H - 1 and not used[max(y - margin, 0):y + margin, max(x - margin, 0):x + margin].any():
                return x, y
        raise RuntimeError('no room for a plant')
    ground = np.nonzero(((off >= int(apart)) & (wide(busy, 24) == 0)).astype(np.uint8)[:, :])
    for kind, n in (('speck', 8), ('clump', 8), ('fibre', 8)):
        for _ in range(n):
            for _ in range(500):
                m = np.zeros((H, W), np.uint8)
                x, y = place(ground, 40)
                if kind == 'speck':
                    d = int(r.integers(4, 13))
                    cv2.circle(m, (x * 16, y * 16), d * 8, 1, -1, shift=4)
                    size = [d]
                elif kind == 'clump':
                    d = int(r.integers(14, 41))
                    for _ in range(6):
                        t, q = r.uniform(0, 6.28), r.uniform(0, d / 4)
                        cv2.circle(m, (int(x + q * np.cos(t)), int(y + q * np.sin(t))), int(d / 4), 1, -1)
                    size = [d]
                else:
                    long, w, t, bend = int(r.integers(40, 201)), int(r.integers(2, 5)), r.uniform(0, 3.14), r.uniform(-.6, .6)
                    s = np.linspace(-.5, .5, 24)
                    pts = np.stack([x + long * (s * np.cos(t) - bend * s * s * np.sin(t)), y + long * (s * np.sin(t) + bend * s * s * np.cos(t))], 1)
                    cv2.polylines(m, [np.round(pts).astype(np.int32)], False, 1, w)
                    size = [long, w]
                b = cv2.boundingRect(m)
                inside = b[0] > 2 and b[1] > 2 and b[0] + b[2] < W - 2 and b[1] + b[3] < H - 2
                if inside and off[m > 0].min() >= int(apart) and not (wide(m, 24) & (used | busy)).any():
                    break
            else:
                raise RuntimeError('no room')
            code = light_of()
            lay(m, code, tint())
            used |= m
            lot.append(dict(what='crumb', kind=kind, x=x, y=y, size=size, light=code, box=b))
    for kind, where in (('on the animal', np.nonzero(core)), ('on its edge', np.nonzero(edge)), ('on its hairs', np.nonzero(thin))):
        for _ in range(8):
            x, y = place(where, 30)
            d, code = int(r.integers(3, 10)), light_of()
            m = np.zeros((H, W), np.uint8)
            cv2.circle(m, (x * 16, y * 16), d * 8, 1, -1, shift=4)
            lay(m, code, tint())
            used |= m
            lot.append(dict(what='glint', kind=kind, x=x, y=y, size=[d], light=code, box=cv2.boundingRect(m)))
    name = 'made' if made else f'butterfly-{seed}' + (f'-apart-{apart}' if apart != 45 else '')
    tifffile.imwrite(OUT / f'planted-{name}.tiff', a, photometric='rgb')
    found = crumbs(OUT / f'planted-{name}.tiff')
    mask = found.mask
    for p in lot:
        m = np.zeros((H, W), np.uint8)
        x, y, w, h = p['box']
        m[y:y + h, x:x + w] = 1
        hit = [c for c in found if c.box[0] < x + w and x < c.box[0] + c.box[2] and c.box[1] < y + h and y < c.box[1] + c.box[3]]
        p['found as'] = [c.kind for c in hit]
        p['found'] = bool(mask[y:y + h, x:x + w].any())
    new = [c for c in found if not any(abs(c.x - p['x']) < 120 and abs(c.y - p['y']) < 120 for p in lot) and not busy[c.y, c.x]]
    c, q = ([p for p in lot if p['what'] == w] for w in ('crumb', 'glint'))
    gives = {'crumbs planted': len(c), 'found': sum(p['found'] for p in c), 'named by their kind': sum(p['kind'] in p['found as'] for p in c),
             'glints planted': len(q), 'taken for crumbs': sum(p['found'] for p in q), 'crumbs before': len(there), 'crumbs after': len(found),
             'new ones where nothing was planted': len(new)}
    gives['line'] = 'PASSED' if gives['found'] == 24 and not gives['taken for crumbs'] else 'FAILED'
    keep(f'line-3-{name}', gives | {'lot': lot})
    print([p for p in lot if (p['what'] == 'crumb') != p['found']])


def near(seed, name='butterfly'):
    """Where crumbs are found: 14 each at 8, 16, 32 and 64 px from the outline as it stood before, 12 between hairs, 8 on the animal."""
    r = np.random.default_rng(int(seed))
    file, body = {'butterfly': (BUTTERFLY, 'butterfly'), 'scarab': (ANIMALS['scarab'][1], 'scarab-finished')}[name]
    a, body, S = np.array(opened(file)), np.load(OUT / f'{body}.npy'), 120
    H, W = body.shape
    off, lit = cv2.distanceTransform(1 - body, cv2.DIST_L2, 5), a.max(2)
    core = cv2.resize(cv2.erode(cv2.resize(body, (W // 4, H // 4), interpolation=cv2.INTER_NEAREST), disc(5)), (W, H), interpolation=cv2.INTER_NEAREST)
    hairs = body & (1 - cv2.dilate(core, disc(30)))
    pocket = np.nonzero((cv2.morphologyEx(hairs, cv2.MORPH_CLOSE, np.ones((61, 61), np.uint8)) > 0) & (lit < 3 * 257))
    used, lot = np.zeros((H, W), np.uint8), []

    def put(what, kind, d, where, fits):
        for _ in range(9000):
            i = int(r.integers(len(where[0])))
            y, x = int(where[0][i]), int(where[1][i])
            if not (S < x < W - S - 1 and S < y < H - S - 1):
                continue
            m, c = np.zeros((2 * S + 1,) * 2, np.uint8), np.s_[y - S:y + S + 1, x - S:x + S + 1]
            if kind == 'speck':
                cv2.circle(m, (S, S), int(r.integers(2, 7)), 1, -1)
            elif kind == 'clump':
                for _ in range(6):
                    cv2.circle(m, tuple(int(S + v) for v in r.integers(-7, 8, 2)), int(r.integers(4, 8)), 1, -1)
            else:
                t, half = r.uniform(0, 3.14), r.uniform(25, 55)
                p = np.array([half * np.cos(t), half * np.sin(t)])
                cv2.line(m, tuple(int(v) for v in S - p), tuple(int(v) for v in S + p), 1, 3)
            if (used[c] & cv2.dilate(m, np.ones((61, 61), np.uint8))).any() or not fits(m > 0, c):
                continue
            soft = np.minimum(g(m.astype(np.float32), .7), 1)[..., None]
            a[c] = np.maximum(a[c], (soft * int(r.integers(16, 201)) * 257 * r.uniform(.75, 1, 3)).astype(np.uint16))
            used[c] |= m
            ys, xs = np.nonzero(m)
            lot.append(dict(what=what, kind=kind, d=d, ys=ys + y - S, xs=xs + x - S))
            return
        print('no room for', what, kind, d)
    dark = lambda m, c: lit[c][m].max() < 4 * 257
    for d in (8, 16, 32, 64):
        where = np.nonzero((off > d) & (off < d + 60) & (lit < 4 * 257))
        for kind in ['speck'] * 6 + ['clump'] * 4 + ['fibre'] * 4:
            put(f'at {d:2} px', kind, d, where, lambda m, c: d - 1.5 <= off[c][m].min() <= d + 2.5 and dark(m, c))
    for kind in ['speck'] * 8 + ['clump'] * 4:
        put('between hairs', kind, 0, pocket, dark)
    for kind in ['speck'] * 4 + ['clump'] * 4:
        put('on the animal', kind, 0, np.nonzero(core), lambda m, c: True)
    del off, lit, core, hairs, pocket, used
    file = OUT / f'near-{name}-{seed}.tiff'
    tifffile.imwrite(file, a, photometric='rgb')
    del a, body
    found = crumbs(file)
    mask, o, told = found.mask, found.animal, {}
    for p in lot:
        in_, x, y = o.body[p['ys'], p['xs']].mean() > .3, p['xs'].mean(), p['ys'].mean()
        said = any(u.name in ('loose hair', 'faint hair') and u.box[0] - 3 <= x <= u.box[0] + u.box[2] + 3 and u.box[1] - 3 <= y <= u.box[1] + u.box[3] + 3
                   for u in o.unsure)
        how = 'found' if mask[p['ys'], p['xs']].mean() > .3 else ('in the outline, named' if said else 'in the outline') if in_ else 'in neither'
        for key in (p['what'], f"{p['what']}, {p['kind']}s"):
            told.setdefault(key, {}).setdefault(how, 0)
            told[key][how] += 1
    keep(f'near-{name}-{seed}', dict(sorted(told.items())))
    del found, mask, o
    file.unlink()


def lit_ground(a, body):
    return int(((a.max(2) > 0) & (body == 0)).sum())


def on_line_4(seed):
    """12 covers by lot on three finished pictures, 6 on the ground and 6 on skin, and 12 crops without one, in one order by lot."""
    r = np.random.default_rng(int(seed))
    room = OUT / f'covers-{seed}'
    room.mkdir()
    (room / 'crops').mkdir()
    crops, log, refused = [], [], []
    for name, file, body, ground, skin in (
            ('butterfly', OUT / 'planted-butterfly-1.tiff', np.load(OUT / 'butterfly.npy'), 6, 2),
            ('scarab', ANIMALS['scarab'][1], np.load(OUT / 'scarab-finished.npy'), 0, 2),
            ('beetle', ANIMALS['beetle'][1], np.load(OUT / 'beetle-finished.npy'), 0, 2)):
        a = opened(file)
        H, W = a.shape[:2]
        now, before = file, lit_ground(a, body)
        step = [before]
        faults = []
        if ground:
            found = crumbs(file)
            faults += [(found[int(i)], None) for i in r.permutation(len(found))[:ground]]
        inside = np.nonzero(cv2.erode(body, disc(45)))
        places = []
        while len(places) < skin * 2 + (4 if not ground else 2):
            i = int(r.integers(len(inside[0])))
            y, x = int(inside[0][i]), int(inside[1][i])
            if 200 < x < W - 200 and 200 < y < H - 200 and all(abs(x - q[0]) + abs(y - q[1]) > 700 for q in places):
                places.append((x, y))
        faults += [((x, y, int(r.integers(7, 19))), 'skin') for x, y in places[:skin]]
        for k, (f, kind) in enumerate(faults):
            out = room / f'{name}-{k}.tiff'
            try:
                c = cover(now, [f], out=out, why='by lot', kind=kind)
            except ValueError as why:
                print(name, 'refused:', why)
                refused.append(dict(animal=name, at=f[:2], why=str(why)))
                assert not out.exists()
                continue
            whole, was = opened(out), opened(now)
            other = np.zeros((H, W), bool)
            for y in range(0, H, 1024):
                other[y:y + 1024] = np.any(whole[y:y + 1024] != was[y:y + 1024], 2)
            stray = int((other & (c.mask == 0)).sum())
            step.append(lit_ground(whole, body))
            d = c.covers[0]
            log.append(dict(animal=name, kind=d['kind'], x=d['x'], y=d['y'], px=d['px'], changed=int(other.sum()), outside=stray, source=d['source']))
            del whole, was
            if now != file:
                now.unlink()
            now = out
        last = opened(now)
        covered = [(q['x'], q['y']) for q in log if q['animal'] == name]
        free = places[skin:]
        if ground:                                  # and six clean pieces of the ground's edge for the six covers there
            ring = np.nonzero(cv2.dilate(body, disc(60)) & (1 - cv2.dilate(body, disc(40))))
            while len(free) < 8:
                i = int(r.integers(len(ring[0])))
                y, x = int(ring[0][i]), int(ring[1][i])
                if 200 < x < W - 200 and 200 < y < H - 200 and all(abs(x - q[0]) > 380 or abs(y - q[1]) > 380 for q in (*covered, *free)):
                    free.append((x, y))
        for (x, y), had in [*((q, True) for q in covered), *((q, False) for q in free[:len(covered)])]:
            dx, dy = (int(v) for v in r.integers(-90, 91, 2))
            x0, y0 = min(max(x + dx - 190, 0), W - 380), min(max(y + dy - 190, 0), H - 380)
            piece = np.asarray(last[y0:y0 + 380, x0:x0 + 380]) // 257
            crops.append((piece.astype(np.uint8), dict(animal=name, x0=x0, y0=y0, cover=[x - x0, y - y0] if had else None)))
        print(name, 'lit px of the ground, before and after every step:', step)
        del last
        if now != file:
            now.unlink()
    order = r.permutation(len(crops))
    key = []
    for n, i in enumerate(order, 1):
        cv2.imwrite(str(room / 'crops' / f'crop-{n:02}.png'), crops[i][0][..., ::-1])
        key.append(crops[i][1] | {'crop': n})
    keep(f'line-4-{seed}', {'covers': len(log), 'refused': refused, 'kinds': [q['kind'] for q in log], 'px changed outside a mask': sum(q['outside'] for q in log), 'log': log, 'key': key})


def real_faults():
    """The finish of the beetle on a newer merge had two faults that nobody planted. What does cover do with them?"""
    file, told = WORK / 'tb-finish2/out/remade/beetle.tif', []
    for what, f, kind in (('the green patch', (2590, 4091, 12), None), ('the pink grains', (5272, 3960, 28), None), ('the pink grains', (5272, 3960, 28), 'colour')):
        out = OUT / f"cover-{what.split()[1]}-{kind or 'patch'}.tif"
        try:
            c = cover(file, [f], out=out, why=what, kind=kind)
        except ValueError as why:
            told.append(dict(what=what, kind=kind, refused=str(why)))
            continue
        x, y = f[:2]
        both = [np.asarray(opened(p)[y - 60:y + 60, x - 60:x + 60]) // 257 for p in (file, out)]
        cv2.imwrite(str(OUT / f"fault-{what.split()[1]}-{kind or 'patch'}.png"), np.hstack(both).astype(np.uint8)[..., ::-1].repeat(4, 0).repeat(4, 1))
        told.append(dict(what=what, kind=kind, record={k: v for k, v in c.covers[0].items() if isinstance(v, (int, float, str, list))}))
        out.unlink()
    keep('faults', {'faults': told})


def asked_for():
    """Which of the lane's own questions find their call among the first three."""
    import bench  # noqa: F401
    from bench.asked import Asked, read
    H = sys.modules['bench.help']
    asker, told = Asked([(name, f'{sentence}, {said}', little) for kind, name, sentence, said, little in H._cards() if kind != 'word']), {}
    for line in (HERE / 'questions.txt').read_text('utf-8').splitlines():
        if line and line[0] != '#':
            question, calls = line.split(' | ')
            how, _, best = read(asker.ask(question))
            names, own = [n for _, n in best[:3]], calls.split()[0]
            fits = how not in ('nothing', 'outside')
            told.setdefault(own, []).append(fits and own in names)
            print('found ' if told[own][-1] else 'or so ' if fits and set(names) & set(calls.split()) else 'MISSED', f'{question}: {how}, {", ".join(names)}')
    print({name: f'{sum(hits)} of {len(hits)}' for name, hits in told.items()})


def keep(name, what):
    print(json.dumps({k: v for k, v in what.items() if k not in ('pieces', 'lot')}, indent=1))
    (OUT / f'{name}.json').write_text(json.dumps(what), 'utf-8')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    {'outline': on_line_1, 'list': on_line_2, 'plant': on_line_3, 'covers': on_line_4, 'near': near, 'faults': real_faults, 'asked': asked_for}[sys.argv[1]](*sys.argv[2:])
