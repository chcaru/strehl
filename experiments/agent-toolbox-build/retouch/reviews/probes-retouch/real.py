"""Does a gate on made edges cry at honest work on REAL skin? run.sh real.py PICTURES [covers | look | legs]. The finished pictures are only read: a crop goes to the reviewer's scratch, and the call gets that.

covers, fixed before the first run: 30 places by lot on each animal, seed 80; skin whose darkest tenth is over 12 of 255, the whole crop within the picture; a circle of 5 to 12 px, covered as the call does it by itself, no shot. No fault lies there, so skin over skin is the honest patch.
Told: laid or refused, edges of kind 'made'. Sheets: before and after at 3 times, those with an edge first, to be looked at.
legs: named by hand in real-legs.txt: animal, x, y of each joint, half width; the joints but the first turn by 10 and by -10 degrees. Then the same from the root."""
import pathlib
import sys

import cv2
import made as M
import numpy as np
import tifffile
from made import bench, retouch, turned

where, mode = pathlib.Path(sys.argv[1]), sys.argv[2]
FILES = {'cyphogastra': 'cyphogastra-c-finished.tiff', 'beetle': 'sternocera-b-deep.tiff', 'scarab': 'green-scarab-a2.tif'}


def crop(a, x, y, r):
    return np.array(a[max(y - r, 0):y + r, max(x - r, 0):x + r, :3])


def made(r):
    try:
        return [e for e in r.edges if e.kind == 'made']
    except ValueError:
        return []


for name, f in FILES.items():
    a = tifffile.imread(where / f)
    print(name, a.shape, a.dtype, flush=True)
    top = np.iinfo(a.dtype).max / 255
    if mode == 'look':
        k = max(a.shape[:2]) // 1500
        v = np.uint8(cv2.resize(a[..., :3], None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA) / top)
        cv2.imencode('.jpg', np.uint8(np.clip(v.astype(float) * 1.6, 0, 255))[..., ::-1])[1].tofile(M.OUT.parent / f'look-{name}.jpg')
        print('  one px of the overview is', k)
        continue
    if mode == 'covers':
        lot, some, tries = np.random.default_rng(80), [], 0
        while len(some) < 30 and tries < 100000:
            tries += 1
            y, x = int(lot.integers(300, a.shape[0] - 300)), int(lot.integers(300, a.shape[1] - 300))
            rad = int(lot.integers(5, 13))
            if np.percentile(crop(a, x, y, 40).max(-1), 10) <= 12 * top:
                continue
            c = crop(a, x, y, 260)
            file = M.save(c)
            try:
                r = retouch(file, (260, 260, rad), out=M.new(), why='nothing is wrong here')
            except ValueError as no:
                some.append((-1, 0, x, y, rad, None))
                continue
            e = made(r)
            some.append((len(e), max((q.sides for q in e), default=0), x, y, rad, np.concatenate([M.crop(c if c.dtype == np.uint16 else c.astype(np.uint16) * 257, 260, 260, 30), M.crop(M.read(r).astype(np.uint16) * (1 if c.dtype == np.uint16 else 257), 260, 260, 30), np.full((180, 8, 3), 90, np.uint8)], 1)))
        laid = [s for s in some if s[0] >= 0]
        print(f'  covers: {len(laid)} laid, {len(some) - len(laid)} refused; a made edge at {sum(s[0] > 0 for s in laid)}: ' + ' '.join(f'({s[2]},{s[3]}) r{s[4]}: {s[0]} edges, {s[1]} sides;' for s in laid if s[0] > 0), flush=True)
        laid.sort(key=lambda s: (-s[0], -s[1]))
        cards = [s[5] for s in laid[:20]] + [np.zeros((180, 368, 3), np.uint8)] * max(20 - len(laid), 0)
        M.sheet(f'real-covers-{name}', *[cards[i:i + 4] for i in range(0, 20, 4)])
        continue
    for n, line in enumerate(open(pathlib.Path(__file__).parent / 'real-legs.txt', encoding='utf-8')):
        who, *q = line.split()
        if who != name:
            continue
        q = np.array(q, float)
        p, half = q[:-1].reshape(-1, 2), q[-1]
        lo = np.maximum(p.min(0) - 350, 0).astype(int)
        hi = (p.max(0) + 350).astype(int)
        c, p = np.array(a[lo[1]:hi[1], lo[0]:hi[0], :3]), p - lo
        file, shown = M.save(c), []
        part = bench.field(file, f'leg {n}', M.round_(p, half), joints=p, edge=2)
        for kind, by in (('inner', [0] + [10] * (len(p) - 2)), ('inner', [0] + [-10] * (len(p) - 2)), ('root', [10] * (len(p) - 1)), ('root', [-10] * (len(p) - 1))):
            try:
                r = retouch(file, part, joints=turned(p, *by), out=M.new(), why=kind)
            except ValueError as no:
                print(f'  leg {n}, {kind} {by[-1]}: refused, {str(no)[:120]}', flush=True)
                continue
            e = made(r)
            print(f'  leg {n}, {kind} {by[-1]:+}: {len(e)} made ' + ' '.join(f'({q.x + lo[0]},{q.y + lo[1]}) {q.sides} sides, {q.step:.0f}' for q in e[:6]) + f'; cut ends {len(r.cut_ends or [])}', flush=True)
            shown.append((np.uint8(np.minimum(M.read(r).astype(float) / top * 1.5, 255)), e))
        if shown:
            h, w = shown[0][0].shape[:2]
            cv2.imencode('.jpg', np.concatenate([np.uint8(np.minimum(c.astype(float) / top * 1.5, 255))] + [v for v, _ in shown], 1)[..., ::-1])[1].tofile(M.OUT.parent / f'real-leg-{n}.jpg')
