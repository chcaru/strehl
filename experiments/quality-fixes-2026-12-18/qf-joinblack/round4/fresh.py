"""The rule on a subject that nothing was tuned on: one window of 1,600 px at the place that fresh-place.py names.
    python -B fresh.py open        fills the window (one whole render, on the card) and finishes every arm. Its caller holds a slot of the card
    python -B fresh.py develop     each arm, and the sharpest plane at every place, through Develop
    python -B fresh.py places      32 places by a rule (see `places`), and the sharpest plane at each
    python -B fresh.py sheets      today, `on` and `untied` in a hidden order beside the sharpest plane
    python -B fresh.py measure     every patch where an arm's colour is changed, held against the sharpest plane
    python -B fresh.py tell <answers.json>"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import json                                                                       # noqa: E402
import os                                                                         # noqa: E402
import pathlib                                                                    # noqa: E402

import numpy as np                                                                # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / 'scripts'))
ME = pathlib.Path('G:/strehl-work/qf-joinblack/fresh')
AT, SIZE = (3200, 5000), 1600
STACKS = 'G:/strehl-work/tb3-recipe/stacks.json'                                  # read only; never printed
MASTER = 'G:/strehl-work/qf-c27/masters/cyphogastra-night/installed/master.tiff'  # an older render of the same stack: Develop measures its tone there
ENV, OFF = 'STREHL_PYRAMID_ONE_EXPOSURE', {'STREHL_GLINT_LAYER': 'off'}
ARMS = {'today': {}, 'on': {ENV: 'on'}, 'untied': {ENV: 'untied'}, 'today-no-layer': OFF, 'on-no-layer': {ENV: 'on'} | OFF, 'untied-no-layer': {ENV: 'untied'} | OFF}
(ME / 'store').mkdir(parents=True, exist_ok=True)
os.environ['BENCH_STORE'], os.environ['BENCH_PROGRAM'] = str(ME / 'store'), 'G:/strehl-work/qf-joinblack/bin/strehl-r5.exe'
import bench                                                                      # noqa: E402


def opened():
    entry = json.loads(pathlib.Path(STACKS).read_text('utf-8'))['stacks']['cyphogastra']
    return bench.window(entry['path'], at=AT, size=SIZE, map=entry['map'])


what = sys.argv[1] if __name__ == '__main__' else ''
if what == 'open':
    w = opened()
    x0, y0 = w.where(0, 0)
    print('planes', len(w.numbers), 'worst', w.worst, 'upright corner', (x0, y0), flush=True)
    import cv2
    for a, sets in ARMS.items():
        f = bench.finish(w, w.recipe | sets)
        np.save(ME / (a + '.npy'), f.light.astype('f4'))
        print(a, f.light.shape, 'true from', f.edge, 'most', float(f.light.max()), flush=True)
        if a == 'today-no-layer':                                                 # the kept planes' colours to the picture's: a fit on blurred, dim light
            u, v = (cv2.GaussianBlur(z.astype('f4'), (0, 0), 12)[::16, ::16].reshape(-1, 3) for z in (f.merge, f.light))
            dim = u.max(1) < np.percentile(u.max(1), 90)
            M = np.linalg.lstsq(u[dim], v[dim], rcond=None)[0]
            left = np.abs(u[dim] @ M - v[dim]).max(1) / v[dim].max(1)
            print('colours by a fit: off by %.3f in the middle, %.3f at 95 %%' % (np.median(left), np.percentile(left, 95)), flush=True)
            np.savez(ME / 'about.npz', M=M, at=(x0, y0))
    for a, b in (('on', 'today'), ('untied', 'on'), ('untied-no-layer', 'on-no-layer')):
        u, v = (np.load(ME / (n + '.npy'), mmap_mode='r') for n in (a, b))
        print(a, 'against', b, ': %d of %d values differ' % ((u != v).sum(), u.size), flush=True)
    sys.exit()

if what:
    import cv2
    from scipy import ndimage as nd
    from bench import develop
    about = np.load(ME / 'about.npz')
    M, (x0, y0) = about['M'].astype('f4'), (int(v) for v in about['at'])
    load = lambda a: np.load(ME / (a + '.npy'), mmap_mode='r')
    seen = lambda a, t='plain': np.load(ME / ('seen-%s-%s.npy' % (a, t)), mmap_mode='r')
    soft = lambda a: cv2.GaussianBlur(np.asarray(a, 'f4'), (0, 0), 2)
    IN, HALF, TONES = 60, 36, {'plain': 0., 'bright': 2.}


def photograph():
    (ME / 'store/stacks.json').write_text(json.dumps({'stacks': {'fresh': {'renders': [MASTER], 'turn': 1}}}))
    return bench.stack('fresh')


def drawn(S, light, stops):
    """The window with this light, as Develop draws it round the photograph's own, 8 bits."""
    def laid(p):
        o = p.light.copy()
        px, py = p.at
        h, w = light.shape[:2]
        a, b, c, d = max(px, x0), max(py, y0), min(px + o.shape[1], x0 + w), min(py + o.shape[0], y0 + h)
        if a < c and b < d:
            o[b - py:d - py, a - px:c - px] = light[b - y0:d - y0, a - x0:c - x0]
        return o
    h, w = light.shape[:2]
    return (np.asarray(develop(laid, {'exposure': stops}, like=S).crop((x0, y0, w, h))) / 257).round().astype('u1')


def sharpest(at):
    """The plane with the most fine structure (1 to 4 px, green) within 14 px of each place; its light, 92 px wide, in the picture's colours."""
    w, best, m = opened(), [(0, 0, None)] * len(at), HALF + 10
    yy, xx = np.mgrid[-14:15, -14:15]
    disc = np.hypot(yy, xx) <= 14
    for q in range(len(w.numbers)):
        o = np.asarray(w.planes[q])
        for i, (x, y) in enumerate(at):
            c = np.ascontiguousarray(o[y - 32:y + 33, x - 32:x + 33, 1])
            e = float(np.sqrt(np.mean((cv2.GaussianBlur(c, (0, 0), 1) - cv2.GaussianBlur(c, (0, 0), 4))[18:47, 18:47][disc] ** 2)))
            if e > best[i][0]:
                best[i] = (e, q, o[y - m:y + m, x - m:x + m] @ M)
        if q % 20 == 0:
            print('plane', q, flush=True)
    return best


def spots(a, b):
    """Where two arms differ as shown: 20 of 255, or a quarter of the light over 5,000 DN of green; 9 px joined."""
    d = np.abs(np.asarray(seen(a), 'i2') - seen(b)).max(2) >= 20
    g, h = (np.asarray(load(q)[..., 1]) for q in (a, b))
    d |= (np.maximum(g, h) > 5000 / 14848) & (np.abs(g - h) > .25 * np.maximum(g, h))
    d[:IN] = d[-IN:] = d[:, :IN] = d[:, -IN:] = False
    lab, k = nd.label(d, np.ones((3, 3)))
    ok = np.bincount(lab.ravel(), minlength=k + 1) >= 9
    ok[0] = False
    d = ok[lab]
    lab, k = nd.label(nd.binary_dilation(d, np.ones((3, 3)), iterations=4))
    return [(int(p[1]), int(p[0])) for p in nd.maximum_position(cv2.blur(d.astype('f4'), (9, 9)), lab, range(1, k + 1))]


if what == 'develop':
    S = photograph()
    for a in ARMS:
        for t, stops in TONES.items():
            np.save(ME / ('seen-%s-%s.npy' % (a, t)), drawn(S, np.asarray(load(a)), stops))
            print(a, t, flush=True)

if what == 'places':
    r, got = np.random.default_rng(2612), []

    def draw(pool, k, kind):
        c = 0
        for i in r.permutation(len(pool)):
            x, y = pool[i]
            if c < k and all(np.hypot(x - q['x'], y - q['y']) >= 100 for q in got):
                got.append(dict(x=int(x), y=int(y), kind=kind, layer=(c + 1) % 2))
                c += 1
        print(kind, len(pool), 'places,', c, 'drawn')
    draw(spots('on', 'untied') + spots('on-no-layer', 'untied-no-layer'), 12, 'on against untied')
    draw(spots('today', 'untied'), 8, 'today against untied')
    g = np.asarray(load('today')[..., 1]).astype('f4')
    top = (g == nd.maximum_filter(g, 25)) & (g > 6 * cv2.blur(g, (64, 64))) & (g > np.percentile(g, 99.5))
    draw([(x, y) for y, x in zip(*np.nonzero(top)) if min(x, y, g.shape[1] - x, g.shape[0] - y) >= IN], 8, 'glint')
    draw([(int(x), int(y)) for x, y in r.integers(IN, min(g.shape) - IN, (400, 2)) if np.median(g[y - 8:y + 9, x - 8:x + 9]) > 60 / 14848], 4, 'anywhere')
    lay = np.array(load('today'))
    for k, (e, q, c) in zip(got, sharpest([(k['x'], k['y']) for k in got])):
        lay[k['y'] - 46:k['y'] + 46, k['x'] - 46:k['x'] + 46] = c
        k['plane'] = q
    S = photograph()
    for t, stops in TONES.items():
        np.save(ME / ('seen-sharp-%s.npy' % t), drawn(S, lay, stops))
    (ME / 'places.json').write_text(json.dumps(got))

if what == 'sheets':
    r, L, key = np.random.default_rng(926), json.loads((ME / 'places.json').read_text()), []
    part = L + [dict(L[i], kind='again') for i in r.choice(len(L), 3, replace=False)] + [dict(L[i], kind='blurred') for i in r.choice(len(L), 3, replace=False)]
    cells = []
    for n, i in enumerate(r.permutation(len(part)), 1):
        k = dict(part[i], n=n)
        T = [a + ('' if k['layer'] or a == 'today' else '-no-layer') for a in ('today', 'on', 'untied')]
        k['order'] = [T[j] for j in r.permutation(3)]
        bad = int(r.integers(3))
        k['bad'] = 'ABC'[bad] if k['kind'] == 'blurred' else ''
        s, rows = np.s_[k['y'] - HALF:k['y'] + HALF, k['x'] - HALF:k['x'] + HALF], []
        for t in TONES:
            c = [np.asarray(seen('sharp', t)[s])]
            for j, a in enumerate(k['order']):
                im = np.asarray(seen('today' if k['bad'] else a, t)[s])
                c.append(cv2.GaussianBlur(im, (0, 0), 2) if k['bad'] and j == bad else im)
            rows.append(np.hstack([np.pad(v.repeat(4, 0).repeat(4, 1), ((0, 4), (0, 4), (0, 0))) for v in c]))
        im = np.vstack(rows)
        head = np.zeros((24, im.shape[1], 3), 'u1')
        for j, z in enumerate(('%d  R' % n, 'A', 'B', 'C')):
            cv2.putText(head, z, (8 + 292 * j, 17), 0, .55, (255, 255, 0), 1, 16)
        cells.append(np.pad(np.vstack([head, im]), ((0, 14), (0, 0), (0, 0)), constant_values=90))
        key.append(k)
    (ME / 'blind').mkdir(exist_ok=True)
    for i in range(0, len(cells), 2):
        cv2.imwrite(str(ME / 'blind' / ('%02d.png' % (i // 2 + 1))), np.vstack(cells[i:i + 2])[..., ::-1])
    (ME / 'key.json').write_text(json.dumps(key))
    print(len(key), 'numbers')

if what == 'measure':
    for layer in ('', '-no-layer'):
        A = ['today', 'on' + layer, 'untied' + layer]
        V = {a: np.asarray(seen(a)) for a in A}
        col = lambda a: soft(a) - soft(a).mean(2, keepdims=True)
        lum = soft(V['today']).mean(2)
        r, made, at = np.random.default_rng(5), V['today'].copy(), []             # ten made veils in dark places: the search must find them
        yy, xx = np.nonzero((lum < 60) & (lum > 4))
        for i in r.permutation(len(xx)):
            x, y = int(xx[i]), int(yy[i])
            if len(at) < 10 and min(x, y, lum.shape[1] - x, lum.shape[0] - y) > IN and all(np.hypot(x - a, y - b) > 150 for a, b in at):
                at.append((x, y))
                e = np.exp(-(np.hypot(*np.ogrid[-20:21, -20:21]) ** 2) / 128)[..., None] * np.array([130, 10, 60])
                made[y - 20:y + 21, x - 20:x + 21] = np.clip(made[y - 20:y + 21, x - 20:x + 21] + e, 0, 255)
        V['made'] = made
        d = np.max([np.abs(col(V[a]) - col(V[b])).max(2) for a, b in ((A[1], A[0]), (A[2], A[0]), (A[2], A[1]), ('made', A[0]))], 0)
        d[:IN] = d[-IN:] = d[:, :IN] = d[:, -IN:] = 0
        lab, m = nd.label(d > 25)
        area = np.bincount(lab.ravel(), minlength=m + 1)
        ids = [i for i in range(1, m + 1) if area[i] >= 25]
        where = [tuple(int(np.clip(v, 46, 1553)) for v in np.median(np.argwhere(lab == i), 0)[::-1]) for i in ids]
        lay, best = np.array(load('today')), sharpest(where)
        for (x, y), (e, q, c) in zip(where, best):
            lay[y - 46:y + 46, x - 46:x + 46] = c
        sharp = soft(drawn(photograph(), lay, 0.))
        T, hit = {a: {} for a in V}, set()
        for i, (x, y), b in zip(ids, where, best):
            p, over = lab == i, {}
            box = np.s_[max(y - 46, 0):y + 46, max(x - 46, 0):x + 46]
            p = p[box]
            t, off = sharp[box], {}
            for a in V:
                z = soft(V[a][box])
                off[a], over[a] = float(np.median(np.abs(z - t).max(2)[p])), float(np.median((z - t).mean(2)[p]))
            for a in (*A[1:], 'made'):
                for word, yes in (('nearer than today', off[a] < off['today'] - 8), ('farther than today', off[a] > off['today'] + 8), ('ADDED', over[a] > 25 and over['today'] <= 12), ('TAKEN AWAY', over[a] <= 12 and over['today'] > 25)):
                    if yes:
                        T[a][word] = T[a].get(word, 0) + 1
                        T[a][word + ' px'] = T[a].get(word + ' px', 0) + int(area[i])
                        if a == 'made' and word == 'ADDED':
                            hit |= {j for j, (u, v) in enumerate(at) if np.hypot(u - x, v - y) < 25}
            if off[A[2]] < off[A[1]] - 8 or off[A[2]] > off[A[1]] + 8:
                word = 'nearer than on' if off[A[2]] < off[A[1]] else 'farther than on'
                T[A[2]][word] = T[A[2]].get(word, 0) + 1
            if any(over[a] > 25 and over['today'] <= 12 for a in A[1:]) or abs(off[A[2]] - off[A[1]]) > 8:
                print('%d,%d %d px plane %d | off the sharp plane: today %.0f, on %.0f, untied %.0f | lighter: %+.0f %+.0f %+.0f' % (x + x0, y + y0, area[i], b[1], off['today'], off[A[1]], off[A[2]], over['today'], over[A[1]], over[A[2]]))
        print('layer' if not layer else 'no layer', len(ids), 'patches; made veils found: %d of %d' % (len(hit), len(at)))
        for a in A[1:]:
            print('  ', a, T[a], flush=True)

if what == 'tell':
    key, T = json.loads((ME / 'key.json').read_text()), {}
    said = {a['n']: a for f in sys.argv[2:] for a in json.loads(pathlib.Path(f).read_text(encoding='utf-8'))}
    for k in key:
        a = said[k['n']]
        name = lambda s: [k['order']['ABC'.index(c)] for c in s if c in 'ABC']
        b, w = name(a['best']), name(a['worst'])
        print('%2d %d,%d plane %s %-20s layer %d | best %s | worst %s | %s%s' % (k['n'], k['x'] + x0, k['y'] + y0, k['plane'], k['kind'], k['layer'], ', '.join(b) or 'alike', ', '.join(w) or '-', a['why'], ' | blurred was %s, said %s' % (k['bad'], a['worst']) if k['bad'] else ''))
        if k['kind'] in ('again', 'blurred'):
            continue
        s = {z.replace('-no-layer', ''): (z in b) - (z in w) for z in k['order']}
        for p, q in (('untied', 'on'), ('untied', 'today'), ('on', 'today')):
            v = T.setdefault((p, q), [0, 0, 0])
            v[0 if s[p] > s[q] else 2 if s[p] < s[q] else 1] += 1
    for (p, q), v in T.items():
        print('%s against %s: better %d, alike %d, worse %d' % (p, q, *v))
