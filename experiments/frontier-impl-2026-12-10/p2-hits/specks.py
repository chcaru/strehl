"""Lane p2-hits: count lone coloured pixels ("specks") in a developed export, and say where they sit.

    python -I specks.py count <arm> [D=8] [list=40]        count on render/<arm>/key-on.tiff
    python -I specks.py control <arm> [D=8] [seed=1]       planted controls on crops of the same export

A speck is a connected group of at most 4 pixels (8-connected) where one channel's 8-bit display code exceeds the
largest value of that channel in the ring around it (7 x 7 window without its central 3 x 3) by at least D codes,
and that channel's excess is at least three times either other channel's (one primary). A real point of light is
lights every channel, or is not alone in its ring, so it fails on colour or contrast; a single photosite hit
carried through the fold is one or two pixels of one primary (census.md 3.7). The ring rule makes a speck's
size test weak (a glint's shoulder pixels have its core in their ring); colour carries the separation.

The count is exact on the ground. On the subject it also counts the scene's own small coloured glints and
grain (thousands on the granulate scarab), so there only the change between two arms means anything.

Where it sits, from the export itself:
  ground  more than half of the 61 x 61 window around it is keyed to exactly (0, 0, 0)
  dark    otherwise, the ring's median luma code is under 40
  lit     otherwise

`control` takes 1024 px crops (the first with most keyed ground, one dark, one lit), counts, plants 30 lone
one-primary pixels (+3 D, random channel) and 30 white Gaussian glints (sigma 1 px, peak +120 codes) in
separate copies, and counts again. Also a green-tinted glint (G 1, R 0.5, B 0.3) and a small glint (sigma
0.6 px). PASS needs, on the ground tile, at least 28 of the 30 planted specks found and no planted glint counted;
the dark and lit tiles' rates are printed as the counter's limits there (texture colours a planted glint's
ring and hides a planted speck).
"""
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

ROOT = pathlib.Path('C:/strehl-scratch/impl/p2-hits/render')
RING = np.ones((7, 7), bool)
RING[2:5, 2:5] = False


def load(arm, name='key-on.tiff'):
    a = tifffile.imread(str(ROOT / arm / name))
    if a.dtype == np.uint16:
        a = a.astype(np.float32) / 257.0
    else:
        a = a.astype(np.float32)
    return a[..., :3]


def find(img, D):
    """-> list of (y, x, size, channel, excess, class) for specks in img (H, W, 3) codes 0..255."""
    H, W = img.shape[:2]
    exc = np.empty_like(img)
    for c in range(3):
        exc[..., c] = img[..., c] - ndi.maximum_filter(img[..., c], footprint=RING, mode='nearest')
    top = exc.argmax(axis=2)
    srt = np.sort(exc, axis=2)
    e1, e2 = srt[..., 2], np.maximum(srt[..., 1], 0)
    cand = (e1 >= D) & (e1 >= 3 * e2)
    lab, n = ndi.label(cand, structure=np.ones((3, 3)))
    if n == 0:
        return []
    sizes = np.bincount(lab.ravel())[1:]
    objs = ndi.find_objects(lab)
    keyed = (img.max(axis=2) == 0).astype(np.float32)
    luma = 0.2126 * img[..., 0] + 0.7152 * img[..., 1] + 0.0722 * img[..., 2]
    out = []
    for i, sl in enumerate(objs):
        if sizes[i] > 4:
            continue
        m = lab[sl] == i + 1
        sub = e1[sl] * m
        j = np.unravel_index(np.argmax(sub), sub.shape)
        y, x = sl[0].start + j[0], sl[1].start + j[1]
        y0, y1, x0, x1 = max(0, y - 30), min(H, y + 31), max(0, x - 30), min(W, x + 31)
        if keyed[y0:y1, x0:x1].mean() > 0.5:
            cls = 'ground'
        else:
            ring = luma[max(0, y - 3):y + 4, max(0, x - 3):x + 4]
            cls = 'dark' if np.median(ring) < 40 else 'lit'
        out.append((int(y), int(x), int(sizes[i]), 'RGB'[top[y, x]], float(e1[y, x]), cls))
    return out


def summary(sp):
    return {c: sum(1 for s in sp if s[5] == c) for c in ('ground', 'dark', 'lit')}


def count(arm, D, nlist):
    img = load(arm)
    sp = find(img, D)
    s = summary(sp)
    print('%s: %d specks (ground %d, dark %d, lit %d), D=%g codes' % (arm, len(sp), s['ground'], s['dark'], s['lit'], D))
    for y, x, size, ch, e, cls in sorted(sp, key=lambda s: -s[4])[:nlist]:
        print('  (%5d, %5d) %-6s %s +%.1f codes, %d px' % (x, y, cls, ch, e, size))
    return sp


def gauss(img, y, x, sigma, peak, tint):
    r = int(4 * sigma) + 1
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    g = np.exp(-(yy ** 2 + xx ** 2) / (2 * sigma ** 2)) * peak
    for c in range(3):
        img[y - r:y + r + 1, x - r:x + r + 1, c] = np.minimum(255, img[y - r:y + r + 1, x - r:x + r + 1, c] + g * tint[c])


def control(arm, D, seed):
    img = load(arm)
    H, W = img.shape[:2]
    keyed = img.max(axis=2) == 0
    luma = 0.2126 * img[..., 0] + 0.7152 * img[..., 1] + 0.0722 * img[..., 2]
    S = 1024
    tiles = [(y, x) for y in range(0, H - S, S // 2) for x in range(0, W - S, S // 2)]
    kf = [keyed[y:y + S, x:x + S].mean() for y, x in tiles]
    lm = [np.median(luma[y:y + S, x:x + S]) for y, x in tiles]
    ground = tiles[int(np.argmax(kf))]
    dark = min((t for t, k, m in zip(tiles, kf, lm) if k < 0.05 and m > 3), key=lambda t: lm[tiles.index(t)], default=None)
    lit = tiles[int(np.argmax(lm))]
    rng = np.random.default_rng(seed)
    ok = True
    for name, (ty, tx) in (('ground', ground), ('dark', dark), ('lit', lit)):
        crop = img[ty:ty + S, tx:tx + S].copy()
        base = find(crop, D)
        pts = [(int(rng.integers(40, S - 40)), int(rng.integers(40, S - 40))) for _ in range(30)]
        a = crop.copy()
        for y, x in pts:
            c = int(rng.integers(0, 3))
            a[y, x, c] = min(255.0, a[y, x, c] + 3 * D)
        sa = find(a, D)
        hit = sum(1 for y, x in pts if any(abs(s[0] - y) <= 1 and abs(s[1] - x) <= 1 for s in sa))
        rows = ['%s tile (%d, %d): %d specks unplanted' % (name, tx, ty, len(base)),
                '  30 lone one-primary pixels planted (+%g codes): %d found at their place, total %d' % (3 * D, hit, len(sa))]
        for gname, sigma, tint in (('white glints sigma 1', 1.0, (1, 1, 1)), ('green glints sigma 1', 1.0, (0.5, 1, 0.3)),
                                   ('white glints sigma 0.6', 0.6, (1, 1, 1))):
            b = crop.copy()
            for y, x in pts:
                gauss(b, y, x, sigma, 120.0, tint)
            sb = find(b, D)
            new = sum(1 for y, x in pts if any(abs(s[0] - y) <= 3 and abs(s[1] - x) <= 3 for s in sb)
                      and not any(abs(s[0] - y) <= 3 and abs(s[1] - x) <= 3 for s in base))
            rows.append('  30 %s planted (+120 codes): %d counted as specks, total %d' % (gname, new, len(sb)))
            ok &= name != 'ground' or new == 0
        ok &= name != 'ground' or hit >= 28
        print('\n'.join(rows))
    print('CONTROL', 'PASS' if ok else 'FAIL')
    return ok


if __name__ == '__main__':
    mode, arm = sys.argv[1], sys.argv[2]
    kv = dict(s.split('=', 1) for s in sys.argv[3:] if '=' in s)
    D = float(kv.get('D', 8))
    if mode == 'count':
        count(arm, D, int(kv.get('list', 40)))
    else:
        sys.exit(0 if control(arm, D, int(kv.get('seed', 1))) else 1)
