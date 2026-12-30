"""The places of part (d2) and their px, cut from the two finished files and the two shots. For this photograph only.

    python -B tiles.py places     the files are of one kind; the 61 places by the page's rules; which share ground -> work/places.json
    python -B tiles.py cut        the px of every place, checks too -> work/cut.npz
    python -B tiles.py look       the known faults of the chosen picture, for the author's eye -> work/look-*.png

Neither file is written. Both are read by rows, never whole."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
import json                                                                     # noqa: E402
import pathlib                                                                  # noqa: E402
import numpy as np                                                              # noqa: E402
import cv2                                                                      # noqa: E402

G = pathlib.Path('G:/strehl-work')
MINE, KEPT = G / 'qf-strayplanes', G / 'qf-mends2/edges-whole-2'
WORK = MINE / 'work'
FILES = {'chosen': G / 'finals-2026-12-26/sternocera-b-deep.tiff', 'second': G / 'finals-2026-12-26-second-read/sternocera-b-deep.tiff'}
PART = 3328, 2816, 5408, 4896                                                   # where the shots exist: x0, y0, x1, y1
FIVE = {'haze': (5041, 3535, 300), 'stump': (4995, 3649, 200), 'strip': (4294, 3641, 200), 'sliver': (3914, 3586, 200), '(i)': (4045, 3560, 300), '(ii)': (4898, 3593, 200)}
PRICES = {'blot': (5274, 3954, 200), 'hair': (3038, 1478, 200)}
JOINED, APART, INSIDE = 70, 150, 20                                             # px, by the page


def opened(name):
    """The file as an array of rows on the disk, and its colour profile."""
    import tifffile
    with tifffile.TiffFile(FILES[name]) as t:
        p = t.pages[0]
        icc = p.tags[34675].value if 34675 in p.tags else b''
        if len(t.pages) != 1 or not p.is_memmappable:
            raise SystemExit(f'{name} cannot be read by rows')
        return np.memmap(FILES[name], p.dtype.newbyteorder(t.byteorder), 'r', p.dataoffsets[0], p.shape), icc


def box(p):
    x, y, s = p
    return x - s // 2, y - s // 2, x + s // 2, y + s // 2


def shared(a, b):
    """px that two boxes share"""
    return max(min(a[2], b[2]) - max(a[0], b[0]), 0) * max(min(a[3], b[3]) - max(a[1], b[1]), 0)


def held(b, by=PART):
    return by[0] <= b[0] and by[1] <= b[1] and b[2] <= by[2] and b[3] <= by[3]


def sheet():
    """The sheet's tiles by the page's rule, and its places. Nothing but the places is read from the list."""
    out, listed, seen, stand = [], [], set(), [(x, y) for x, y, _ in FIVE.values()]
    for line in (G / 'blind-b/sheet-17/list.txt').read_text('utf-8').splitlines():
        some = [t.strip() for t in line.split('|')[1].split(';')]
        at = [tuple(int(v) for v in t.split(',')) for t in some if not t.startswith('part')]
        parts = next((int(t[-1]) for t in some if t.startswith('part')), 1)
        listed += at
        x, y = (sum((min(v), max(v))) / 2 for v in zip(*at))
        if parts > 1 and (x, y) in seen:
            continue
        seen.add((x, y))
        for i, j in ((-100, -100), (100, -100), (-100, 100), (100, 100)) if parts == 4 else ((0, 0),):
            a, b = x + i, y + j
            if all(np.hypot(a - p, b - q) > JOINED for p, q in stand):
                stand.append((a, b))
                out.append((int(a), int(b), 300 if parts == 2 else 200))
    return out, listed


def places():
    (a, one), (b, two) = opened('chosen'), opened('second')
    one, two = (v[:24] + v[36:] for v in (bytes(one), bytes(two)))                # but for the 12 bytes that say when the profile was written
    print('size and depth', a.shape, a.dtype, b.shape, b.dtype, '; colour profiles', len(one), len(two), 'bytes,', 'the same' if one == two else 'NOT the same')
    if a.shape != b.shape or a.dtype != b.dtype or one != two:
        raise SystemExit('the two files are not of one kind: stopped')
    lit = np.stack([(np.asarray(a[i]) > 0).any(-1)[::4] for i in range(0, len(a), 4)]).astype(np.float32)       # every fourth px each way
    share = cv2.blur(lit, (50, 50), borderType=cv2.BORDER_CONSTANT)             # of 200 px round it, not pure black
    del lit
    rows, listed = sheet()
    out = [{'kind': 'five', 'name': n, 'at': p} for n, p in FIVE.items()] + [{'kind': 'sheet', 'name': f'{p[0]}, {p[1]}', 'at': p} for p in rows]
    if left := [p for p in listed if not any(held((p[0] - INSIDE, p[1] - INSIDE, p[0] + INSIDE, p[1] + INSIDE), box(t['at'])) for t in out)]:
        raise SystemExit(f'in no tile: {left}')
    out += [{'kind': 'price', 'name': n, 'at': p} for n, p in PRICES.items()]
    h, w = a.shape[:2]

    def by_lot(seed, many, kind, ok):
        lot, got = np.random.default_rng(seed), 0
        for n in range(200000):
            x, y = int(lot.integers(100, w - 100)), int(lot.integers(100, h - 100))
            if ok(x, y) and all(np.hypot(x - t['at'][0], y - t['at'][1]) >= APART for t in out):
                out.append({'kind': kind, 'name': f'{x}, {y}', 'at': (x, y, 200)})
                got += 1
                if got == many:
                    print(kind, many, 'after', n + 1, 'draws')
                    return
        raise SystemExit(f'{kind}: only {got} of {many} have room')

    here = lambda x, y: float(share[y // 4, x // 4])
    inside = lambda x, y: held((x - 100, y - 100, x + 100, y + 100))
    apart = lambda x, y: not shared((x - 100, y - 100, x + 100, y + 100), PART)
    by_lot(294, 10, 'lot', lambda x, y: inside(x, y) and here(x, y) >= .5)
    by_lot(295, 6, 'form', lambda x, y: apart(x, y) and here(x, y) >= .5)
    by_lot(296, 2, 'outline', lambda x, y: apart(x, y) and .3 <= here(x, y) <= .7)
    lot, room = np.random.default_rng(297), []
    for n in range(400000):                                                    # the places of the checks: they may share a tenth of a tile with a place, and nothing with each other
        x, y = int(lot.integers(PART[0] + 100, PART[2] - 100)), int(lot.integers(PART[1] + 100, PART[3] - 100))
        b = box((x, y, 200))
        if here(x, y) >= .9 and all(shared(b, box(t['at'])) <= 4000 for t in out) and not any(shared(b, box((*q, 200))) for q in room):
            room.append((x, y))
    print('places for checks', len(room), room)
    out += [{'kind': 'check', 'name': f'{x}, {y}', 'at': (x, y, 200)} for x, y in room]
    for t in out:
        t['shots'] = held(box(t['at']))
    for limit in (0, 4000, 8000, 12000):
        g = list(range(len(out)))
        for i, s in enumerate(out):
            for j, t in enumerate(out[:i]):
                if shared(box(s['at']), box(t['at'])) > limit:
                    g = [g[j] if v == g[i] else v for v in g]
        size = sorted((g.count(v) for v in set(g)), reverse=True)
        print(f'groups of tiles that share over {limit} px:', len(size), 'the largest', size[:8])
        for t, v in zip(out, g):
            t[f'group {limit}'] = v
    (WORK / 'places.json').write_text(json.dumps(out, indent=1), 'utf-8')
    print({k: sum(t['kind'] == k for t in out) for k in ('five', 'sheet', 'lot', 'form', 'outline', 'price', 'check')})


def cut():
    some, got = json.loads((WORK / 'places.json').read_text('utf-8')), {}
    for name in FILES:
        a, _ = opened(name)
        for n, t in enumerate(some):
            x0, y0, x1, y1 = box(t['at'])
            got[f'{n} {name}'] = np.array(a[y0:y1, x0:x1])
    for name in ('one', 'two'):
        a = np.load(KEPT / f'rim-shot-{name}.npy', mmap_mode='r')
        for n, t in enumerate(some):
            if t['shots']:
                x0, y0, x1, y1 = box(t['at'])
                got[f'{n} {name}'] = np.array(a[y0 - PART[1]:y1 - PART[1], x0 - PART[0]:x1 - PART[0]])
    np.savez(WORK / 'cut.npz', **got)
    print(len(got), 'squares of', len(some), 'places')


def look(*which):
    some, z = json.loads((WORK / 'places.json').read_text('utf-8')), np.load(WORK / 'cut.npz')
    for n, t in enumerate(some):
        if t['name'] in which or t['kind'] in which:
            row = [z[f'{n} {k}'] for k in (('chosen', 'second', 'one') if t['kind'] == 'check' else ('chosen', 'one')) if f'{n} {k}' in z]
            v = np.hstack([np.uint8((np.uint32(r) + 128) // 257).repeat(3, 0).repeat(3, 1) for r in row])
            for q in range(0, t['at'][2], 20):
                v[:8 if q % 100 else 20, q * 3:q * 3 + 2] = 255
                v[q * 3:q * 3 + 2, :8 if q % 100 else 20] = 255
            cv2.imwrite(str(WORK / f"look-{t['at'][0]}-{t['at'][1]}.png"), v[..., ::-1])
            print(t['name'], v.shape)


if __name__ == '__main__':
    {'places': places, 'cut': cut, 'look': look}[sys.argv[1]](*sys.argv[2:])
