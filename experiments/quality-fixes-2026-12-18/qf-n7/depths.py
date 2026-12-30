"""Section 1.0 of the page: which planes are the near pair of each thing, and the strips for an eye. The finished picture is not opened.

    python -B depths.py name                  which plane each box names, and whether it has a voice: depths.json in the scratch
    python -B depths.py strips DECK KEYS      five strips and two more by lot (seed 409) into DECK, with a READ-ME; the key into KEYS

The number: in the root of the green light the sum of the squares of the detail of a pixel or two, the middle of three planes that follow each other, as `sharpest` picks its single shot.
The light of the merge under the finish (up-clean.npy) gives the colours of the strips and nothing else; alpha.npy says what is black ground."""
import base64
import hashlib
import json
import secrets
import zlib

import sharp as s
from sharp import bench, np, pathlib, sys
import cv2

_finest, root = (getattr(sys.modules['bench.sharpest'], k) for k in ('_finest', 'root'))
RUN = next(pathlib.Path('G:/strehl-work/qf-mends/store/through').iterdir())
FOUND = pathlib.Path('G:/strehl-work/qf-n7/local/depths.json')
alpha = np.load(RUN / 'alpha.npy', mmap_mode='r')


LETTERS = 'ABCDEFGHIJKLMNOPQR'


def round_about(p):
    """A plane, and those 4, 8 and 16 to each side of it."""
    return [] if p is None else [p, *(p + d for d in (-16, -8, -4, 4, 8, 16))]


def whole(name):
    return bench.window(s.STORE / s.WINDOWS[name]).wide


def read(w, boxes):
    """For each (x, y, width, height, less ground) of the upright merge its number in every plane."""
    (x0, y0), cuts = w.where(0, 0), []
    for x, y, a, b, less in boxes:
        c = np.s_[y - y0 - 8:y - y0 + b + 8, x - x0 - 8:x - x0 + a + 8]
        m = np.pad(np.ones((b, a), bool), 8)
        cuts.append((c, m & (np.asarray(alpha[y - 8:y + b + 8, x - 8:x + a + 8]) >= 128) if less else m))
    has = np.zeros((len(boxes), len(w.numbers)))
    for k in range(len(w.numbers)):
        green = root(w.planes[k][..., 1])
        for q, (c, m) in enumerate(cuts):
            has[q, k] = float((_finest(np.ascontiguousarray(green[c]))[m] ** 2).sum())
    return has


def voice(has, numbers):
    """(The plane named or None, times the median, how far its best planes lie apart, the plane of the highest number)."""
    m = np.array([np.median(has[max(k - 1, 0):k + 2]) for k in range(len(has))])
    k, best = int(m.argmax()), np.flatnonzero(m >= .8 * m.max())
    times, span = float(m.max() / np.median(m)), int(best[-1] - best[0])
    return (numbers[k] if times >= 1.5 and span <= 12 else None), round(times, 2), span, numbers[k]


def grown(x, y, a, b, least=20):
    p, q = max(least - a, 0), max(least - b, 0)
    return x - p // 2, y - q // 2, a + p, b + q


def by_thing(m, x, y, a, b):
    """The plane that `.thing` names: the most frequent of its map in the box, x and y from the window's corner."""
    some, n = np.unique(m['plane'][(y + 1) // 2:(y + b) // 2, (x + 1) // 2:(x + a) // 2], return_counts=True)
    return int(some[n.argmax()])


def name():
    out = {}
    for window in ('one', 'two'):
        w, boxes, words = whole(window), [], []
        for what, (where, x0, x1, y0, y1) in s.THINGS.items():
            if where != window:
                continue
            x, y, a, b = x0 - s.X, y0 - s.Y, x1 - x0 + 1, y1 - y0 + 1
            for word, i, j in (('box', 0, 0), ('left', 0, -1), ('right', 0, 1), ('above', -1, 0), ('below', 1, 0)):
                boxes.append((*grown(x + j * a, y + i * b, a, b), False))
                words.append((what, word))
            for g in (12, 24):
                boxes.append((x - g, y - g, a + 2 * g, b + 2 * g, True))
                words.append((what, f'grown by {g}'))
        for (what, word), has in zip(words, read(w, boxes)):
            o = out.setdefault(what, {'has': {}})
            o[word], o['has'][word] = voice(has, w.numbers), has.tolist()
        m = np.load(s.TO / f'sharp-{window}.npz')
        for what in {q for q, _ in words}:
            _, x0, x1, y0, y1 = s.THINGS[what]
            o = out[what]
            o['by .thing'] = by_thing(m, x0 - s.X - int(m['corner'][0]), y0 - s.Y - int(m['corner'][1]), x1 - x0 + 1, y1 - y0 + 1)
            by = next((k for k in ('box', 'grown by 12', 'grown by 24') if o[k][0] is not None), None)
            beside = [o[k][0] for k in ('left', 'right', 'above', 'below') if o[k][0] is not None]
            o |= {'named by': by, 'plane': o[by][0] if by else None, 'beside': beside, 'their middle': int(np.median(beside)) if len(beside) > 1 else None}
            if by:
                has, k = o['has'][by], w.numbers.index(o['plane'])
                o['pair'] = [o['plane'], w.numbers[max((q for q in (k - 1, k + 1) if 0 <= q < len(has)), key=lambda q: has[q])]]
    FOUND.write_text(json.dumps(out), 'utf-8')
    for what, o in out.items():
        print(what, json.dumps({k: v for k, v in o.items() if k != 'has'}), flush=True)


def places():
    """Two boxes of window one by lot. A: `.thing` names the blurred disc of a glint, and the finest detail has a plain voice 12 planes or more away. B: a plain voice, and the seven planes all far from it."""
    w, m = whole('one'), np.load(s.TO / 'sharp-one.npz')
    (x0, y0), rng = w.where(0, 0), np.random.default_rng(409)
    ok = (m['fine'] < .16) & (m['times'] > 100) & m['told']
    ok[:60], ok[-60:], ok[:, :60], ok[:, -60:] = False, False, False, False
    i, j = np.indices(ok.shape, sparse=True)
    for where, a, b, c, d in s.THINGS.values():
        if where == 'one':
            ok &= np.hypot(2 * i + y0 - (c + d) / 2 + s.Y, 2 * j + x0 - (a + b) / 2 + s.X) > 150
    at = np.argwhere(ok)
    at = 2 * at[rng.permutation(len(at))[:150]] + (y0, x0)
    boxes = [(int(x) - 10, int(y) - 10, 20, 20, False) for y, x in at]
    boxes = [b for b in boxes if (np.asarray(alpha[b[1] - 70:b[1] + 90, b[0] - 70:b[0] + 90]) > 250).all()]
    wide = read(w, boxes + [(x - 12, y - 12, a + 24, b + 24, False) for x, y, a, b, _ in boxes])
    got = {}
    for b, has, more in zip(boxes, wide, wide[len(boxes):]):
        plane, times, _, _ = voice(has, w.numbers)
        disc = by_thing(m, b[0] - x0, b[1] - y0, 20, 20)
        again = voice(more, w.numbers)[0]
        if plane is None or times < 4 or again is None or abs(again - plane) > 2:
            continue
        if 'A' not in got and abs(plane - disc) >= 12 and 17 < disc < 166 and has[w.numbers.index(disc)] < .3 * has[w.numbers.index(plane)]:
            got['A'] = (b[:4], disc, plane)
        elif 'B' not in got:
            far = [q for q in (plane - 45, plane + 45, plane - 85, plane + 85) if 17 < q < 166]
            if len(far) > 1:
                got['B'] = (b[:4], far[0], plane, far[1])
        if len(got) == 2:
            return got
    sys.exit(f'too few by this lot: {got}')


def strips(deck, keys):
    deck, keys, found = pathlib.Path(deck), pathlib.Path(keys), json.loads(FOUND.read_text('utf-8'))
    rows, two = [], places()
    for what, o in found.items():
        where, x0, x1, y0, y1 = s.THINGS[what]
        p = o['plane'] or o['by .thing']
        other = o['their middle'] if o['their middle'] and abs(o['their middle'] - p) > 5 else None
        more = [o['by .thing'], *round_about(other)]
        rows.append((what, where, (x0 - s.X, y0 - s.Y, x1 - x0 + 1, y1 - y0 + 1), p, more, None))
    rows += [('A', 'one', two['A'][0], two['A'][1], round_about(two['A'][2]), two['A'][2]), ('B', 'one', two['B'][0], two['B'][1], round_about(two['B'][3]), two['B'][2])]
    draw(rows, deck, keys, 'Seven strips, strip-1 to strip-7')


def draw(rows, deck, keys, how_many):
    """A strip for each (what, window, box, plane offered, more planes, the sharp plane of a test), in an order and under letters by lot; the READ-ME; and the key, which lies elsewhere."""
    deck, keys = pathlib.Path(deck), pathlib.Path(keys)
    deck.mkdir(parents=True), keys.mkdir(parents=True)
    lot, light, key = np.random.default_rng(secrets.randbits(128)), np.load(RUN / 'up-clean.npy', mmap_mode='r'), []
    windows = {n: whole(n) for n in ('one', 'two')}
    for n, at in enumerate(lot.permutation(len(rows)), 1):
        what, where, (x, y, a, b), p, more, true = rows[int(at)]
        w, R, Z = windows[where], 60, 3
        x0, y0 = w.where(0, 0)
        c = np.s_[y - y0 - R:y - y0 + b + R, x - x0 - R:x - x0 + a + R]
        own, look = np.array(w.whole[c], np.float32).reshape(-1, 3), np.array(light[y - R:y + b + R, x - R:x + a + R], np.float32).reshape(-1, 3)
        on = (own.min(1) > 5) & (own.max(1) < 12000)
        mean = own[on].mean(1, keepdims=True)
        M = np.linalg.lstsq(own[on] / mean, look[on] / mean, rcond=None)[0]
        planes = list(dict.fromkeys(q for q in [*round_about(p), *more] if q in w.numbers))
        planes = [planes[int(q)] for q in lot.permutation(len(planes))]
        cuts = [np.maximum(np.array(w.planes[w.numbers.index(q)][c], np.float32) @ M, 0) for q in planes]
        top = np.quantile(np.stack([v.max(2) for v in cuts]), .985)
        cells = []
        for letter, v in zip(LETTERS, cuts):
            v = np.uint8(255 * np.clip(np.cbrt(v / top), 0, 1) + .5)
            v = cv2.copyMakeBorder(cv2.resize(v, None, fx=Z, fy=Z, interpolation=cv2.INTER_NEAREST), 26, 14, 5, 5, cv2.BORDER_CONSTANT, value=(40, 40, 40))
            for q in (5 + Z * R, 5 + Z * (R + a)):                              # the ticks at the frame stand at the two ends of the box
                cv2.line(v, (q, 16), (q, 25), (255, 255, 255), 2)
                cv2.line(v, (q, v.shape[0] - 13), (q, v.shape[0] - 4), (255, 255, 255), 2)
            for q in (26 + Z * R, 26 + Z * (R + b)):
                cv2.line(v, (0, q), (4, q), (255, 255, 255), 2)
                cv2.line(v, (v.shape[1] - 5, q), (v.shape[1] - 1, q), (255, 255, 255), 2)
            cells.append(cv2.putText(v, letter, (8, 19), cv2.FONT_HERSHEY_SIMPLEX, .62, (255, 230, 120), 2, cv2.LINE_AA))
        pages = [cells[q:q + 9] for q in range(0, len(cells), 9)]
        files = []
        for part, some in zip('ab', pages):
            some = some + [np.full_like(some[0], 40)] * (-len(some) % 3)
            page = np.vstack([np.hstack(some[q:q + 3]) for q in range(0, len(some), 3)])
            if max(page.shape) > 1500:
                sys.exit(f'a strip is too large: {page.shape}')
            files.append(f'strip-{n}{part if len(pages) > 1 else ""}.png')
            cv2.imwrite(str(deck / files[-1]), page[..., ::-1])
        key.append({'strip': n, 'what': what, 'plane named': p, 'sharp plane of a test': true, 'letters': dict(zip(LETTERS, planes)), 'sha256': [hashlib.sha256((deck / q).read_bytes()).hexdigest() for q in files]})
        print('strip', n, len(cells), 'pictures', files, page.shape, flush=True)
    (keys / 'key.sealed').write_bytes(base64.b85encode(zlib.compress(json.dumps(key).encode(), 9)))
    (deck / 'READ-ME.txt').write_text(how_many + """. Some have two pages, a and b, and count as one strip. Each strip shows one small piece of the back of a beetle several times, under letters.
In each picture of a strip the camera was focused at another depth. All pictures of a strip have the same brightness.
The white ticks at the frame stand at the edges of a small box in the middle: two above, two below, two at each side. Look at what lies in that box.

One question for each strip: IN WHICH PICTURE IS THE SURFACE AT THE TICKS SHARPEST?
A soft disc of light, or a ring, is not a surface: it is a light that is out of focus. Say which letters show only that.
"none" (no picture is sharp there) and "cannot tell" are full answers. Take them where they are true.

Look at every strip by eye. Write the answers to a file:
{"1": {"sharpest": "C", "only a glow or a ring": ["A", "F"], "why": "in a few words"}, "2": {"sharpest": "none", ...}, ...}
""", 'utf-8', newline='\n')
    print('the key', hashlib.sha256((keys / 'key.sealed').read_bytes()).hexdigest())


if __name__ == '__main__':
    {'name': name, 'strips': strips}[sys.argv[1]](*sys.argv[2:])
