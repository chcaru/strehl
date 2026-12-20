"""Lane qf-huekeep round 3: the owner pairs in two forms, written and checked.

Form A (one file): crops/pair-h4/<pic>-x..-hdr.avif, today's window on the left, hue-light's on the
right, an 8 px black gap, written by the ignored test qfk_pair. Checked: each side's AV1 payload,
coded alone by the same test (-left.av1 / -right.av1), occurs byte for byte in the product's own crop
export of the same window (unset for today, STREHL_HDR_SHOULDER=hue-light for the new form); the
decoded halves against the decoded product crops; the gap black.

Form B (two files for flipping): the product's crop exports, today (unset) and hue-light, copied and
their `clli` payloads (MaxCLL, MaxFALL; 4 bytes) set to the same values, the larger of each on the two
sides, in place, with no re-encode. Checked: read back, both `clli` equal; every other byte equal to
the source file; decoded codes equal to the source's.

`hue` versions of the same windows are copied, unpatched, to record-hue/ (for the record).

usage: python pairs_r3.py <out dir>
"""
import os
import shutil
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from decode import codes_of  # noqa: E402

S = 'C:/strehl-scratch/impl/qf-huekeep'
WINDOWS = [  # (pair number in the captions, picture, x, y, name for the owner)
    (1, 'dragonfly', 5952, 2496, 'dragonfly-x5952-y2496'),
    (2, 'dragonfly', 9024, 1536, 'dragonfly-x9024-y1536'),
    (3, 'green-scarab', 5760, 3072, 'green-scarab-x5760-y3072'),
    (4, 'butterfly', 0, 1344, 'butterfly-x0-y1344'),
    (5, 'green-gold-pub', 4800, 4224, 'green-gold-scarab-x4800-y4224'),
]


def boxes(b, want=(b'colr', b'clli', b'av1C', b'pixi', b'ispe')):
    out = {}
    for w in want:
        i = b.find(w)
        if i >= 4:
            n = int.from_bytes(b[i - 4:i], 'big')
            out[w.decode()] = (i - 4, b[i - 4:i - 4 + n])
    return out


def clli(b):
    o, v = boxes(b)['clli']
    assert len(v) == 12, len(v)
    return int.from_bytes(v[8:10], 'big'), int.from_bytes(v[10:12], 'big'), o + 8


def patch(src, dst, cll, fall):
    b = bytearray(open(src, 'rb').read())
    _, _, at = clli(bytes(b))
    b[at:at + 2] = cll.to_bytes(2, 'big')
    b[at + 2:at + 4] = fall.to_bytes(2, 'big')
    open(dst, 'wb').write(bytes(b))
    a = open(src, 'rb').read()
    moved = [i for i in range(len(a)) if a[i] != b[i]]
    assert len(a) == len(b) and all(at <= i < at + 4 for i in moved), (src, moved[:8])
    return len(moved)


out = sys.argv[1]
for sub in ('form-a', 'form-b', 'record-hue'):
    os.makedirs(f'{out}/{sub}', exist_ok=True)
for n, pic, x, y, name in WINDOWS:
    stem = f'{pic}-x{x}-y{y}-384x384-hdr'
    today, new = f'{S}/crops/unset-h4/{stem}.avif', f'{S}/crops/hue-light/{stem}.avif'
    hue, pair = f'{S}/crops/hue-h4/{stem}.avif', f'{S}/crops/pair-h4/{stem}.avif'
    # Form A
    ok = []
    for side, prod in (('left', today), ('right', new)):
        payload = open(f'{pair}-{side}.av1', 'rb').read()
        ok.append(payload in open(prod, 'rb').read())
    ca = codes_of(pair).astype(int)
    ct, cn = codes_of(today).astype(int), codes_of(new).astype(int)
    assert ca.shape[:2] == (384, 2 * 384 + 8), ca.shape
    gap = ca[:, 384:392]
    dl, dr = np.abs(ca[:, :384] - ct).max(2), np.abs(ca[:, 392:] - cn).max(2)
    a_name = f'{out}/form-a/{name}-384-today-left-hue-light-right.avif'
    shutil.copyfile(pair, a_name)
    cl_a = clli(open(pair, 'rb').read())[:2]
    print(f'{n} {name} form A: {os.path.getsize(pair)} bytes, 776 x 384, clli {cl_a}; each side coded alone '
          f'is the product crop\'s payload byte for byte: today {ok[0]}, hue-light {ok[1]}; decoded halves '
          f'against the product crops: today max {dl.max()} codes (p99 {np.percentile(dl, 99):.0f}), hue-light '
          f'max {dr.max()} (p99 {np.percentile(dr, 99):.0f}); gap codes Y max {gap[..., 0].max()} '
          f'(PQ black is 0)')
    # Form B
    bt, bn = open(today, 'rb').read(), open(new, 'rb').read()
    (t1, t2, _), (n1, n2, _) = clli(bt), clli(bn)
    cll, fall = max(t1, n1), max(t2, n2)
    dt, dn = f'{out}/form-b/{name}-384-today.avif', f'{out}/form-b/{name}-384-hue-light.avif'
    mt, mn = patch(today, dt, cll, fall), patch(new, dn, cll, fall)
    rt, rn = open(dt, 'rb').read(), open(dn, 'rb').read()
    bx_t, bx_n = boxes(rt), boxes(rn)
    same = [k for k in bx_t if bx_t[k][1] == bx_n[k][1]]
    diff = [k for k in bx_t if bx_t[k][1] != bx_n[k][1]]
    codes_same = (np.array_equal(codes_of(dt), codes_of(today)), np.array_equal(codes_of(dn), codes_of(new)))
    print(f'{n} {name} form B: clli before today {(t1, t2)} hue-light {(n1, n2)}; written both {(cll, fall)} '
          f'(bytes changed: today {mt}, hue-light {mn}); read back today {clli(rt)[:2]} hue-light '
          f'{clli(rn)[:2]}; boxes equal {same}; differ {diff}; decoded codes unchanged by the patch {codes_same}')
    shutil.copyfile(hue, f'{out}/record-hue/{name}-384-hue.avif')
