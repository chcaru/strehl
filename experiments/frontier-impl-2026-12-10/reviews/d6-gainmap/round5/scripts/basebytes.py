"""Review: is a one-file AVIF's primary (base) AV1 payload found whole inside its SDR twin's file? Control: the
other pair's twin (must not be found).

  python basebytes.py <both.avif> <twin.avif> <other-twin.avif>
"""
import sys
from pathlib import Path


def be(b, o, n):
    return int.from_bytes(b[o:o + n], 'big')


def boxes(b, off, end):
    out = []
    while off + 8 <= end:
        size = be(b, off, 4)
        out.append((b[off + 4:off + 8], off, off + size))
        off += size
    return out


def primary_payload(b):
    meta = [x for x in boxes(b, 0, len(b)) if x[0] == b'meta'][0]
    kids = boxes(b, meta[1] + 12, meta[2])
    pitm = [x for x in kids if x[0] == b'pitm'][0]
    pid = be(b, pitm[1] + 12, 2)
    iloc = [x for x in kids if x[0] == b'iloc'][0]
    s = iloc[1] + 12
    n = be(b, s + 2, 2)
    p = s + 4
    for _ in range(n):
        if be(b, p, 2) == pid:
            o, l = be(b, p + 6, 4), be(b, p + 10, 4)
            return b[o:o + l]
        p += 14


both, twin, other = (Path(a).read_bytes() for a in sys.argv[1:4])
base = primary_payload(both)
print({'base_bytes': len(base), 'found_in_twin': twin.find(base) >= 0, 'found_in_other_twin_control': other.find(base) >= 0,
       'twin_primary_equals_base': primary_payload(twin) == base})
