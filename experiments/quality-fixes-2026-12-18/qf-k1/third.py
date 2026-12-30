"""Two hard places at the outline: the merge's or the finish's? And the third file beside the second-read one. Lines: pass-lines-third.md. For this photograph only. No fold.

    python -B third.py file THIRD                 the third file against the second-read one, in bands
    python -B third.py master CURED UNSET         the two masters, carried to finished steps

All files are read only, by a memory map or strip by strip."""
import sys

import floor as F                                                               # first: the guard of memory, the scratch folders and the look for a flag
import cv2
import numpy as np

import halos as H

PLACES = {'the blot': (5274, 3954), 'the second spot': (3981, 3614), 'the teal piece': (4539, 3147), 'row 5': H.ROWS['5'], 'row 6': H.ROWS['6'], '3026,1533': (3026, 1533), '2995,1508': (2995, 1508)}
ASKED = {'the blot': ('yes', 'no'), 'row 6': ('no', None), '3026,1533': None, '2995,1508': None}
R, NEAR, IN, PART, LEAST, MISS = 100, 25, 30, 10, 20, 3


def rows(f, a, b):
    """Rows a to b of an uncompressed master, strip by strip: its strips do not lie in one piece."""
    import tifffile
    with tifffile.TiffFile(f) as t:
        p = t.pages[0]
        high, wide, colours = p.shape
        assert p.compression == 1 and p.predictor == 1 and not p.is_tiled and p.planarconfig == 1 and (high, wide) == (6336, 9504)
        n, kind = p.rowsperstrip, p.dtype.newbyteorder(t.byteorder)
        first, last = a // n, (b - 1) // n
        got = [np.fromfile(f, kind, p.databytecounts[k] // kind.itemsize, offset=p.dataoffsets[k]).reshape(-1, wide, colours) for k in range(first, last + 1)]
    return np.concatenate(got)[a - first * n:b - first * n].astype(np.float32)


def file(third):
    H.FILES['third'] = third
    a, b = H.source('third')[0], H.source('second')[0]
    assert a.shape == b.shape
    any_, two, lit, box = 0, 0, 0, []
    for y in range(0, len(a), 256):
        u, v = (np.asarray(q[y:y + 256, :, :3], np.int32) for q in (a, b))
        d = np.abs(u - v).max(-1)
        on = v.max(-1) >= 4 * 257
        any_, two, lit = any_ + int((d > 0).sum()), two + int(((d > 514) & on).sum()), lit + int(on.sum())
        i, j = np.nonzero(d > 514)
        box += [(int(q // 64 * 64), int((p + y) // 64 * 64)) for p, q in zip(i, j)]
    cells, many = np.unique(np.array(box).reshape(-1, 2), axis=0, return_counts=True)
    print('px off by any amount', any_, '; lit px off by over 2 steps', two, 'of', lit, '; squares of 64 px that hold such px (x, y, how many), the greatest first', [(*map(int, cells[k]), int(many[k])) for k in np.argsort(-many)[:12]], 'of', len(cells))
    for n, (x, y) in PLACES.items():
        d = np.abs(H.cut('third', x, y, 60) - H.cut('second', x, y, 60)).max(-1)[H.far(60) <= 60]
        print(n, 'within 60 px: off by any amount', int((d > 0).sum()), '; by over 2 steps', int((d > 2).sum()))
    H.pink()
    print('edges, steps', {r: {n: round(H.edge(n, r), 1) for n in H.FILES} for r in H.ROWS})


def master():
    masters = {'cured': sys.argv[2], 'unset': sys.argv[3]}
    maps = {n: cv2.imread(str(H.MADE / f'chosen/{n}.png'), 0) for n in ('outline', 'filled', 'laid')}
    far, came = H.far(R), {}
    i, j = np.mgrid[-R:R, -R:R]
    for n, known in ASKED.items():
        x, y = PLACES[n]
        s = np.s_[y - R:y + R, x - R:x + R]
        up = {}
        for k, m in masters.items():
            up[k] = np.rot90(rows(m, x - R, x + R)[:, 9504 - y - R:9504 - y + R, :3], 1)
        second, chosen = H.cut('second', x, y, R), H.cut('chosen', x, y, R)

        def form(v):
            q = np.log(np.maximum(v, 0) + 1e-3)
            a, b, c = np.moveaxis(q, -1, 0)
            return np.stack([np.ones_like(a), a, b, c, a * a, b * b, c * c, a * b, a * c, b * c], -1)
        sound = (far >= IN) & (far <= R) & (chosen.max(-1) >= 8) & (maps['outline'][s] == 255) & (maps['filled'][s] == 0) & (maps['laid'][s] == 0)
        fit, held = sound & ((i + j) % 2 == 0), sound & ((i + j) % 2 == 1)
        A, B = form(up['unset'])[fit].astype(float), chosen[fit].astype(float)
        w = np.ones(len(A))
        for _ in range(20):
            C = np.linalg.lstsq(A * w[:, None], B * w[:, None], rcond=None)[0]
            w = 1 / np.sqrt(np.maximum(np.abs(A @ C - B).max(-1), .5))
        carried = {k: np.clip(form(v) @ C, 0, 255) for k, v in up.items()}
        miss = float(np.median(np.abs(carried['unset'] - chosen).max(-1)[held]))
        apart = np.abs(second - chosen).max(-1)
        piece = (far <= NEAR) & (apart > PART)
        base = float(np.median(apart[piece])) if piece.any() else 0.
        share = {k: float(np.median(np.abs(v - second).max(-1)[piece])) / base if base else None for k, v in carried.items()}
        word = lambda q: 'yes' if q <= 1 / 3 else 'no' if q >= 2 / 3 else 'in part'
        good = piece.sum() >= LEAST and miss <= MISS
        came[n] = tuple(word(share[k]) for k in masters) if good else ('no word',) * 2
        mid = lambda v: np.median(v[piece], 0).round(1).tolist()
        print(f'\n{n}: the piece', int(piece.sum()), 'px; the map from', int(fit.sum()), 'px misses the other half by', round(miss, 1), 'steps; share left', {k: None if q is None else round(q, 2) for k, q in share.items()}, '->', came[n])
        print('   middle of the piece, steps, red green blue: second-read file', mid(second), 'chosen file', mid(chosen), '; carried: its master', mid(carried['cured']), 'the chosen one\'s', mid(carried['unset']))
        print('   lit in the file and black in its carried master, px within 25', int(((far <= NEAR) & (second.max(-1) >= 10) & (carried['cured'].max(-1) < 5)).sum()), '; black in the file and lit in the carried master: second-read', int(((far <= NEAR) & (second.max(-1) < 5) & (carried['cured'].max(-1) >= 10)).sum()), 'chosen', int(((far <= NEAR) & (chosen.max(-1) < 5) & (carried['unset'].max(-1) >= 10)).sum()))
        np.savez(H.OUT / f'third-{n.replace(",", "-").replace(" ", "-")}.npz', second=second, chosen=chosen, piece=piece, **carried)
    right = all(k is None or k == g for n, known in ASKED.items() if known for k, g in zip(known, came[n]))
    print('\nCONTROLS', {n: came[n] for n, k in ASKED.items() if k}, 'hold; the test counts' if right else 'FAIL: the test does not count')


if __name__ == '__main__':
    file(sys.argv[2]) if sys.argv[1] == 'file' else master()
