"""Review qf-huekeep round 3: walk every ISOBMFF box of the owner pairs and compare the sides.

usage: python boxes3.py <owner-pairs-r3 dir> <lane crops dir>
"""
import glob
import os
import sys

import imagecodecs
import numpy as np

CONTAINERS = {b'meta': 4, b'iprp': 0, b'ipco': 0, b'dinf': 0, b'iinf': 6, b'iref': 4}


def walk(b, start, end, path, out):
    i = start
    while i + 8 <= end:
        n = int.from_bytes(b[i:i + 4], 'big')
        t = b[i + 4:i + 8]
        h = 8
        if n == 1:
            n = int.from_bytes(b[i + 8:i + 16], 'big')
            h = 16
        if n == 0:
            n = end - i
        p = path + '/' + t.decode('latin1')
        if t == b'mdat':
            out.append((p, i, n, None))
        else:
            out.append((p, i, n, bytes(b[i + h:i + n])))
        if t in CONTAINERS:
            skip = CONTAINERS[t]
            if t == b'iinf':
                ver = b[i + h]
                skip = 6 if ver == 0 else 8
            walk(b, i + h + skip, i + n, p, out)
        i += n
    return out


def boxes(path):
    b = open(path, 'rb').read()
    return b, walk(b, 0, len(b), '', [])


def seqhdr(av1c):
    # av1C: 4 bytes of fields, then configOBUs
    f = av1c[0:4]
    prof = f[1] >> 5
    hi = (f[2] >> 6) & 1
    twelve = (f[2] >> 5) & 1
    mono = (f[2] >> 4) & 1
    sx, sy = (f[2] >> 3) & 1, (f[2] >> 2) & 1
    return dict(profile=prof, high_bitdepth=hi, twelve_bit=twelve, mono=mono, subx=sx, suby=sy,
                config_obus=av1c[4:].hex())


def describe(path):
    b, bx = boxes(path)
    d = {}
    for p, o, n, v in bx:
        key = p
        k = 0
        while key in d:
            k += 1
            key = f'{p}#{k}'
        d[key] = v
    return b, bx, d


def payload(b, bx):
    # iloc extents are not parsed; the mdat body is the payload for one-item files
    for p, o, n, v in bx:
        if p.endswith('mdat'):
            return b[o + 8:o + n]
    return None


pairs, crops = sys.argv[1], sys.argv[2]
for t in sorted(glob.glob(f'{pairs}/form-b/*-today.avif')):
    h = t.replace('-today.avif', '-hue-light.avif')
    bt, bxt, dt = describe(t)
    bh, bxh, dh = describe(h)
    keys = sorted(set(dt) | set(dh))
    differ = [k for k in keys if k not in ('/mdat',) and dt.get(k) != dh.get(k)
              and not k.endswith('iloc')]
    print(os.path.basename(t)[:-11])
    print('  boxes:', ' '.join(k for k in keys))
    print('  differ (beyond mdat and iloc offsets):', differ)
    for k in keys:
        if k.endswith('clli') or k.endswith('mdcv') or k.endswith('colr') or k.endswith('pixi') \
                or k.endswith('ispe'):
            print(f'  {k}: today {dt.get(k).hex() if dt.get(k) is not None else None} '
                  f'hue-light {dh.get(k).hex() if dh.get(k) is not None else None}')
    for k in keys:
        if k.endswith('av1C'):
            print('  av1C today', seqhdr(dt[k]), '\n  av1C hue  ', seqhdr(dh[k]))
    pt, ph = payload(bt, bxt), payload(bh, bxh)
    # sequence header OBU inside the payload (first OBU after temporal delimiter)
    print('  payload bytes', len(pt), len(ph), ' first 24 bytes equal:', pt[:24] == ph[:24],
          pt[:24].hex(), ph[:24].hex())
    # file vs the product crop it came from: only clli bytes may move
    stem = os.path.basename(t)
    # form A
    name = os.path.basename(t)[:-len('-384-today.avif')]
    a = glob.glob(f'{pairs}/form-a/{name}-*.avif')[0]
    ba, bxa, da = describe(a)
    print('  form A boxes:', ' '.join(sorted(da)))
    for k in sorted(da):
        if k.endswith(('clli', 'mdcv', 'colr', 'pixi', 'ispe')):
            ref = dt.get(k)
            print(f'  form A {k}: {da[k].hex()}  (form-B today {ref.hex() if ref is not None else None})')
        if k.endswith('av1C'):
            print('  form A av1C', seqhdr(da[k]))
    pa = payload(ba, bxa)
    print('  form A payload first 24 bytes', pa[:24].hex())
    ca = imagecodecs.avif_decode(ba).astype(int)
    ctd, chd = imagecodecs.avif_decode(bt).astype(int), imagecodecs.avif_decode(bh).astype(int)
    L, R = ca[:, :384], ca[:, 392:]
    dl, dr = np.abs(L - ctd), np.abs(R - chd)
    print(f'  form A halves vs form-B files (decoded codes): left max {dl.max()} mean {dl.mean():.3f}; '
          f'right max {dr.max()} mean {dr.mean():.3f}; gap max {ca[:, 384:392].max()}')
    # codec error by side, against the one-side files: is the joint encode symmetric?
    print(f'  form A share of codes differing: left {(dl.max(2) > 0).mean():.3f} right {(dr.max(2) > 0).mean():.3f}')
    print(f'  form A peak code (1023) count: left {(L.max(2) >= 1023).sum()} right {(R.max(2) >= 1023).sum()}; '
          f'form B today {(ctd.max(2) >= 1023).sum()} hue-light {(chd.max(2) >= 1023).sum()}')
