"""qf-review-apcompare: life-size jobs on the butterfly (decisions of 2026-12-07: f/8 over f/5.6 x1.23 to x1.37).

    python -I gen_bf.py <cache dir> <jobs.jsonl>

Reference: f/8, 25 frames 8 apart (a survey cluster at life size). Arm: f/5.6 centred 11 units higher (the
table's offset), at the old geometry (9 frames 24 apart, 0.6 of a 40-unit sharp depth), the new (17 frames a
quarter depth apart, for a sharp depth of 40 and of 45) and 13 frames; planned positions mapped to the stack's
nearest plane (8 apart). Six places along the stack.
"""
import json
import struct
import sys
from pathlib import Path

CACHE, OUT = Path(sys.argv[1]), Path(sys.argv[2])


def focus_list(key):
    b = (CACHE / (key + '.bin')).read_bytes()
    p = 0
    (n,) = struct.unpack_from('<I', b, p)
    p += 4
    out = []
    for _ in range(n):
        (f,) = struct.unpack_from('<d', b, p)
        p += 8
        (l,) = struct.unpack_from('<I', b, p)
        p += 4 + l
        (nt,) = struct.unpack_from('<I', b, p)
        p += 4 + nt * (7 * 8 + 1)
        out.append(f)
    return out


F8, F56 = focus_list('bf800'), focus_list('bf560')


def near(grid, x):
    g = min(grid, key=lambda v: abs(v - x))
    return g if abs(g - x) <= 4.5 else None


def arm(grid, c, n, s):
    got = []
    for k in range(n):
        g = near(grid, c + s * (k - (n - 1) / 2))
        if g is not None and g not in got:
            got.append(g)
    return got


jobs = []
for c in (22377, 22489, 22601, 22713, 22825, 22937):
    ref = [v for v in F8 if abs(v - c) <= 96.5]
    for name, n, s in (('g9x24', 9, 24.0), ('g17w40', 17, 10.0), ('g17w45', 17, 11.25), ('g13w40', 13, 10.0)):
        a = arm(F56, c + 11, n, s)
        jobs.append({'name': 'bf-%s-c%d' % (name, c), 'reference': 800, 'group': 'bf-' + name, 'centre': c,
                     'arms': [{'f': 800, 'key': 'bf800', 'focus': ref}, {'f': 560, 'key': 'bf560', 'focus': a}]})
OUT.write_text(''.join(json.dumps(j) + '\n' for j in jobs))
print(len(jobs), 'jobs', len(F8), F8[:3], len(F56), F56[:3])
