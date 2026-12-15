"""Review: where two AVIF files of the same export differ, byte by byte, and which item holds those bytes (by the
file's iloc; versions 0 and 1, offset and length sizes read from the box). Prints the differing ranges, the items they
fall in, and the decoded Exif text around them.

  python diffbytes.py <a.avif> <b.avif>
"""
import sys
from pathlib import Path

import numpy as np


def be(b, o, n):
    return int.from_bytes(b[o:o + n], 'big')


def boxes(b, off, end):
    out = []
    while off + 8 <= end:
        size = be(b, off, 4)
        out.append((b[off + 4:off + 8], off, off + size))
        off += size
    return out


def items(b):
    meta = [x for x in boxes(b, 0, len(b)) if x[0] == b'meta'][0]
    kids = boxes(b, meta[1] + 12, meta[2])
    types = {}
    iinf = [x for x in kids if x[0] == b'iinf'][0]
    v = b[iinf[1] + 8]
    start = iinf[1] + 12 + (2 if v == 0 else 4)
    for t, s, e in boxes(b, start, iinf[2]):
        iv = b[s + 8]
        if iv >= 2:
            idw = 2 if iv == 2 else 4
            iid = be(b, s + 12, idw)
            types[iid] = b[s + 12 + idw + 2:s + 12 + idw + 6].decode('latin1')
    il = [x for x in kids if x[0] == b'iloc'][0]
    s = il[1] + 8
    ver = b[s]
    os_, ls = b[s + 4] >> 4, b[s + 4] & 15
    bs, ix = b[s + 5] >> 4, (b[s + 5] & 15 if ver in (1, 2) else 0)
    p = s + 6
    n = be(b, p, 2 if ver < 2 else 4)
    p += 2 if ver < 2 else 4
    out = {}
    for _ in range(n):
        iid = be(b, p, 2 if ver < 2 else 4)
        p += 2 if ver < 2 else 4
        if ver in (1, 2):
            p += 2
        p += 2
        base = be(b, p, bs) if bs else 0
        p += bs
        ec = be(b, p, 2)
        p += 2
        ext = []
        for _ in range(ec):
            if ver in (1, 2) and ix:
                p += ix
            o = be(b, p, os_)
            p += os_
            l = be(b, p, ls)
            p += ls
            ext.append((base + o, base + o + l))
        out[iid] = (types.get(iid, '?'), ext)
    return out


a, b = (Path(x).read_bytes() for x in sys.argv[1:3])
print('sizes', len(a), len(b))
if len(a) != len(b):
    print('lengths differ')
    sys.exit()
d = np.flatnonzero(np.frombuffer(a, np.uint8) != np.frombuffer(b, np.uint8))
print('differing bytes', len(d))
if len(d):
    its = items(a)
    for iid, (t, ext) in its.items():
        inside = sum(int(((d >= s) & (d < e)).sum()) for s, e in ext)
        if inside:
            print(f'item {iid} {t}: {inside} differing bytes')
    lo, hi = int(d.min()), int(d.max())
    print('range', lo, hi, 'a:', a[lo - 12:hi + 12], 'b:', b[lo - 12:hi + 12])
