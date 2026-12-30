"""The places of line 1.1 by lot, and the strips for the second eye. No likeness is reckoned here.

    WALK=walk-lots python -B lots.py DECK KEYS      by the launcher. Written: lots.json; the strips; the key.
    WALK=walk-lots python -B lots.py glints         how near a glint each place of lots.json lies, told anew; no place and no strip is touched

A place is taken only if its box and its box grown by 24 px both have a voice and name planes within 5 of each other; the pair is that of the larger box. A box under 20 px a side is asked grown to 20.

Told of each lot: how many were passed over, and how many of the taken ones lie within 20 px of a glint. A GLINT here: 9 px or more together whose largest colour is over white (1) in the light before the last row, the older lanes' own rule (qf-fusion/scripts/scatter.py)."""
import json
import sys

import walk as W
import depths as d
from sharp import THINGS
from walk import both, choose, cv2, np

X, Y, OUT = both.X, both.Y, W.HERE / 'lots.json'
_blur = sys.modules['bench.sharpest']._blur
parts, codes = W.grid() + W.mends(), np.load(both.OUT / 'finished-both-5.npy', mmap_mode='r')
alpha, held = (np.load(W.t._folder / f'{n}.npy', mmap_mode='r') for n in ('alpha', 'held'))
windows = {n: d.whole(n) for n in ('one', 'two')}
AWAY, G = [(150, 500), (90, 300), (40, 150), (20, 60)], 15                      # px from what is busy, and from a cut edge: the farthest places first
KINDS = ['blocks', 'ribs', 'streak', 'thread', 'blocks', 'ribs']                # whose size the six made cases have


def ground(name):
    """Of a window: the light, the fine detail and the black ground of the finished picture, and how far each px is from the five, from all that was filled, mended or laid back, from a cut edge and from a glint."""
    w = windows[name]
    (x0, y0), (h, wide) = w.where(0, 0), w.shape
    c = np.s_[y0:y0 + h, x0:x0 + wide]
    L = W.before(c, parts)
    r = np.cbrt(np.maximum(L, 0)).mean(2)
    fine, black = (_blur(r, 1.) - _blur(r, 2.5)) ** 2, np.float32(np.asarray(alpha[c]) < 128)
    busy = cv2.morphologyEx(np.uint8(np.asarray(held[c]) & (np.asarray(alpha[c]) == 255)), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    for i, j, _, m in parts:
        a, b, e, f = max(i, y0), max(j, x0), min(i + m.shape[0], y0 + h), min(j + m.shape[1], x0 + wide)
        if a < e and b < f:
            busy[a - y0:e - y0, b - x0:f - x0] |= m[a - i:e - i, b - j:f - j] > 0
    for q in choose.AGAIN + choose.TOOTH:
        if not W.gone(q):
            cv2.circle(busy, (q[0] - x0, q[1] - y0), q[2] + 4, 1, -1)
    five = np.zeros((h, wide), np.uint8)
    for where, b, e, f, g in THINGS.values():
        five[max(f - Y - y0, 0):max(g - Y - y0 + 1, 0), max(b - X - x0, 0):max(e - X - x0 + 1, 0)] = 1
    n, which, stat, _ = cv2.connectedComponentsWithStats(np.uint8(L.max(2) > 1), connectivity=8)
    glint = np.uint8((stat[:, 4] >= 9)[which] & (which > 0))
    if not glint.any():
        sys.exit(f'no glint in window {name}: the rule for them is wrong')
    print('window', name, 'glints', int((stat[1:, 4] >= 9).sum()), 'share of px', round(float(glint.mean()), 5), flush=True)
    away = lambda m: cv2.distanceTransform(np.uint8(m == 0), cv2.DIST_L2, 5) if m.any() else np.full((h, wide), 1e6, np.float32)
    i, j = np.indices((h, wide), np.float32, sparse=True)
    W_, H_ = W.t.S.size
    edge = np.minimum.reduce(np.broadcast_arrays(*[np.float32(1e6) if q else v for v, q in ((i, y0 == 0), (h - 1 - i, y0 + h == H_), (j, x0 == 0), (wide - 1 - j, x0 + wide == W_))]))
    return dict(light=np.maximum(L, 0).mean(2), fine=fine, black=black, five=away(five), busy=away(busy), glint=away(glint), edge=edge, corner=(x0, y0), root=r)


grounds = {n: ground(n) for n in windows}


def in_order(seed, name, w, h, count, own=None, some=None, taken=(), part=1 / 3):
    """Up to `count` boxes of w x h px of a window in the order of the lot, the farthest from all that is busy first. own = (light, detail, black share) of a thing: within `part` of them."""
    g, size = grounds[name], (w + 2 * G, h + 2 * G)
    mean = {k: cv2.blur(g[k], size) for k in ('light', 'fine', 'black')}
    fits = mean['black'] == 0
    if own:
        fits = (np.abs(mean['light'] / own[0] - 1) <= part) & (np.abs(np.sqrt(mean['fine'] / own[1]) - 1) <= part) & (np.abs(mean['black'] - own[2]) <= (.15 if own[2] > .05 else .03))
    fits = fits & (some if some is not None else True)
    lim = max(size) // 2 + 60
    fits[:lim], fits[-lim:], fits[:, :lim], fits[:, -lim:] = False, False, False, False
    rng, got, told, (x0, y0) = np.random.default_rng(seed), [], [], g['corner']
    for away, edge in AWAY:
        ok = np.argwhere(fits & (g['five'] > 150) & (g['busy'] > away + max(w, h) / 2) & (g['edge'] > edge))
        told.append(len(ok))
        for i, j in ok[rng.permutation(len(ok))][:20000] if len(ok) else ():
            if len(got) == count:
                break
            if all(np.hypot(i - a, j - b) >= max(w, h) + 30 for a, b, _ in [*got, *taken]):
                got.append((int(i), int(j), away))
    return [dict(window=name, box=[int(x0 + j - w // 2), int(y0 + i - h // 2), w, h], away=away) for i, j, away in got], got, told


def around(name, x, y, w, h):
    """Light, detail (squared) and share of black ground in the 15 px round a box, without the box."""
    g, out = grounds[name], []
    x0, y0 = g['corner']
    for k in ('light', 'fine', 'black'):
        big, own = (g[k][y - y0 - r:y - y0 + h + r, x - x0 - r:x - x0 + w + r] for r in (G, 0))
        out.append(float((big.sum() - own.sum()) / (big.size - own.size)))
    return out


def to_glint(p):
    g, (x, y, w, h) = grounds[p['window']], p['box']
    x0, y0 = g['corner']
    return round(float(g['glint'][y - y0:y - y0 + h, x - x0:x - x0 + w].min()), 1)


def heard(some):
    """Each place asked in its box and in the box grown by 24 px: the planes named, and the pair of the larger."""
    for name, w in windows.items():
        mine = [p for p in some if p['window'] == name and 'pair' not in p]
        boxes = [(*d.grown(*p['box']), False) for p in mine] + [(x - 24, y - 24, a + 48, b + 48, True) for x, y, a, b in (p['box'] for p in mine)]
        has = d.read(w, boxes) if mine else ()
        for p, small, large in zip(mine, has, has[len(mine):]):
            (a, ta, _, _), (b, tb, _, _) = d.voice(small, w.numbers), d.voice(large, w.numbers)
            p |= {'small box': a, 'times': ta, 'larger box': b, 'its times': tb, 'glint, px': to_glint(p), 'pair': None}
            if a is None or b is None or abs(a - b) > 5:
                continue
            k = w.numbers.index(b)
            p['pair'] = [b, w.numbers[max((q for q in (k - 1, k + 1) if 0 <= q < len(large)), key=lambda q: large[q])]]
            m = np.array([np.median(small[max(q - 1, 0):q + 2]) for q in range(len(small))])
            m[[abs(q - b) <= 12 for q in w.numbers]] = -1
            p['other top'] = w.numbers[int(m.argmax())]


def far_planes(some):
    """For each place the planes 20 or more from its pair that differ from the pair's mean by 12 steps or more there, the calm light taken off: [(plane, steps)], a plane standing for itself and the next."""
    matrix, calm = W.t._matrix(windows['one']), lambda v: v - cv2.GaussianBlur(v, (0, 0), 6)
    for name, w in windows.items():
        mine = [p for p in some if p['window'] == name]
        (x0, y0), R = w.where(0, 0), 28
        for p in mine:
            x, y, a, b = p['box']
            p['cut'], p['cube'] = np.s_[y - y0 - R:y - y0 + b + R, x - x0 - R:x - x0 + a + R], []
        for k in range(len(w.numbers) if mine else 0):
            light = w.planes[k]
            for p in mine:
                p['cube'].append(np.array(light[p['cut']], np.float32) @ matrix)
        for p in mine:
            x, y, a, b = p['box']
            c, cube = np.s_[y - R:y + b + R, x - R:x + a + R], p.pop('cube')
            picture, own = np.cbrt(np.maximum(W.before(c, parts), 0)), np.asarray(codes[c[0].start + Y:c[0].stop + Y, c[1]], np.float32) / 257
            slope = np.array([max(np.polyfit(picture[..., q].ravel(), own[..., q].ravel(), 1)[0], 1) for q in range(3)], np.float32)
            i, j = (w.numbers.index(q) for q in p['pair'])
            near, p['far'] = (cube[i] + cube[j]) / 2, []
            for k in range(len(cube) - 1):
                if min(abs(k - i), abs(k + 1 - i)) >= 20:
                    e = calm((cube[k] + cube[k + 1]) / 2) - calm(near)
                    s = _blur((np.cbrt(np.maximum(near + e, 0)) - np.cbrt(np.maximum(near, 0))) * slope, 1.)[25:-25, 25:-25]
                    if np.abs(s).max() >= 12:
                        p['far'].append([w.numbers[k], round(float(np.abs(s).max()), 1)])
            del p['cut'], cube


if __name__ == '__main__' and sys.argv[1:] == ['glints']:
    out = json.loads(OUT.read_text('utf-8'))
    for p in [*(p for v in out['calm'].values() for p in v), *(p for v in out['made'] for p in v), *out['thread'], *out['squares']]:
        p['glint, px'] = to_glint(p)
    for n, (q, a, b, c, e) in THINGS.items():
        o, near = out['things'][n], to_glint(dict(window=q, box=[a - X, c - Y, b - a + 1, e - c + 1]))
        o |= {'px from a glint': near, 'within 20 px of a glint': sum(p['glint, px'] <= 20 for p in out['calm'][n]), 'as near to a glint as the thing': sum(p['glint, px'] <= near for p in out['calm'][n])}
        print(n, near, o['taken'], o['within 20 px of a glint'], o['as near to a glint as the thing'], sorted(p['glint, px'] for p in out['calm'][n]))
    print('made', [v[0]['glint, px'] for v in out['made']])
    OUT.write_text(json.dumps(out, indent=1) + '\n', 'utf-8', newline='\n')
    sys.exit()

if __name__ == '__main__':
    things = {n: (q, a - X, c - Y, b - a + 1, e - c + 1) for n, (q, a, b, c, e) in THINGS.items()}
    lots, told = {}, {}
    for k, (n, (q, *box)) in enumerate(things.items()):
        lots[n], _, told[n] = in_order([401, k], q, *box[2:], 120, own=around(q, *box))
    made, taken = [], {'one': [], 'two': []}
    for k, n in enumerate(KINDS):
        some, got, _ = in_order([408, k], things[n][0], *things[n][3:], 16, taken=taken[things[n][0]])
        taken[things[n][0]] += got
        made.append(some)
    g = grounds['one']                                                          # a thread: one way runs through the box, and its drawing is in the upper quarter
    gx, gy = cv2.Sobel(_blur(g['root'], 1.), cv2.CV_32F, 1, 0), cv2.Sobel(_blur(g['root'], 1.), cv2.CV_32F, 0, 1)
    size = things['thread'][3:]
    a, b, c = (cv2.blur(v, size) for v in (gx * gx, gy * gy, gx * gy))
    strong = cv2.blur(g['fine'], size)
    thread, got, _ = in_order([408, 6], 'one', *size, 16, some=(np.sqrt((a - b) ** 2 + 4 * c * c) / np.maximum(a + b, 1e-12) > .75) & (strong > np.quantile(strong[g['black'] == 0], .75)), taken=taken['one'])
    square, _, _ = in_order([408, 7], 'one', 10, 10, 24, taken=taken['one'] + got)
    heard([*(p for v in lots.values() for p in v), *(p for v in made for p in v), *thread, *square])
    out = {'things': {}, 'calm': {}, 'made': [], 'made, size of': KINDS}
    for n, v in lots.items():
        ok, near = [p for p in v if p['pair']][:20], to_glint(dict(window=things[n][0], box=things[n][1:]))
        seen = v.index(ok[-1]) + 1 if len(ok) == 20 else len(v)
        out['calm'][n] = ok
        out['things'][n] = {'px from a glint': near, 'light, detail, black share round it': [round(q, 6) for q in around(*things[n])], 'px to choose from, by distance': told[n], 'of the lot seen': seen, 'taken': len(ok),
                            'passed over': seen - len(ok), 'within 20 px of a glint': sum(p['glint, px'] <= 20 for p in ok), 'as near to a glint as the thing': sum(p['glint, px'] <= near for p in ok)}
        print(n, json.dumps(out['things'][n]), flush=True)
    some = [[p for p in v if p['pair']][:6] for v in made]
    far_planes([p for v in some for p in v])
    for n, v, all_ in zip(KINDS, some, made):
        v = [p for p in v if p['far']]
        out['made'].append(v)
        print('made, size of', n, 'seen', len(all_), 'with a pair', sum(p['pair'] is not None for p in all_), 'with a far plane', len(v), [(p['box'], p['pair'], p['glint, px'], len(p['far'])) for p in v[:2]], flush=True)
    out['thread'], out['squares'] = [p for p in thread if p['pair']][:4], [p for p in square if p['pair']][:4]
    print('threads', [(p['box'], p['pair']) for p in out['thread']], '; squares', len(out['squares']))
    OUT.write_text(json.dumps(out, indent=1) + '\n', 'utf-8', newline='\n')
    if any(not v for v in out['made']) or any(len(v) < 2 for v in out['calm'].values()) or not out['thread'] or len(out['squares']) < 4:
        sys.exit('a lot gives too few: no strip is drawn')

    rows, all_ = [], [(n, k) for n, v in out['calm'].items() for k in range(len(v))]
    lot = np.random.default_rng(410).permutation(len(all_))
    for k, v in enumerate(out['made']):
        rows.append((f'made {k}', v[0]['window'], tuple(v[0]['box']), v[0]['pair'][0], [v[0]['other top']], None))
    for q in lot[:8]:
        n, k = all_[int(q)]
        p = out['calm'][n][k]
        rows.append((f'calm {n} {k}', p['window'], tuple(p['box']), p['pair'][0], [p['other top']], None))
    has = json.loads(d.FOUND.read_text('utf-8'))['blocks']['has']['box']
    m, numbers = np.array([np.median(has[max(q - 1, 0):q + 2]) for q in range(len(has))]), windows['one'].numbers
    m[[abs(q - 114) <= 12 for q in numbers]] = -1
    top = numbers[int(m.argmax())]
    print('the other top of the box of the blocks', top)
    rows.append(('test, 114 offered', 'one', things['blocks'][1:], 114, [top if abs(top - 144) <= 4 else 144], 144))
    for q in lot[8:]:                                                           # the test with no sharp plane: the next calm place whose sharp plane has room on one side
        n, k = all_[int(q)]
        p = out['calm'][n][k]
        far = [v for v in (p['pair'][0] - 45, p['pair'][0] + 45) if 17 < v < 166]
        if far:
            rows.append(('test, none', p['window'], tuple(p['box']), far[0], [far[0] + (20 if far[0] > p['pair'][0] else -20)], p['pair'][0]))
            break
    d.draw(rows, sys.argv[1], sys.argv[2], f'{len(rows)} strips, strip-1 to strip-{len(rows)}')
