"""qf-review-apcompare: jobs for the replay harness (aperture-check-replay.rs).

    python -I gen_jobs.py <cache dir> <jobs.jsonl>

Every arm is a list of focus positions of a cached source; the product's `analyse` judges it.
Series positions: 59902 + 15 i, i = 0..32 (rig day 12's aperture series, two rounds).
"""
import json
import struct
import sys
from pathlib import Path

CACHE = Path(sys.argv[1])
OUT = Path(sys.argv[2])
P = [59902 + 15 * i for i in range(33)]
BUSIEST = 60142
OFFSET = {560: 11.5, 1100: -2.1, 630: 7.0, 710: 3.0}  # table offsets for 560/1100 (lane, VERIFIED below)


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


jobs = []


def job(name, arms, reference=800, **extra):
    j = {'name': name, 'reference': reference,
         'arms': [{'f': f, 'key': k, 'focus': [float(x) for x in fs]} for f, k, fs in arms]}
    j.update(extra)
    jobs.append(j)


def ref_series(r, phase):
    return (800, 'r%d-f800' % r, P[phase::2])


P1 = [f for f in focus_list('p1all') if 59873 <= f <= 60408]


def ref_p1():
    return (800, 'p1all', P1)


REFS = {'s0': lambda r: ref_series(r, 0), 's1': lambda r: ref_series(r, 1), 'p1': lambda r: ref_p1()}


def nearest_grid(x):
    i = min(range(33), key=lambda k: abs(P[k] - x))
    return P[i], abs(P[i] - x)


def product_arm(f, n=17, spacing=30.05, centre=None):
    """Positions as the product plans them, mapped to the series' nearest frame; planned ones more than
    7.5 units beyond the series are dropped."""
    c = BUSIEST + OFFSET[f] if centre is None else centre
    want = [c + spacing * (k - (n - 1) / 2) for k in range(n)]
    got = []
    for w in want:
        g, d = nearest_grid(w)
        if d <= 7.5 and g not in got:
            got.append(g)
    return got


PROD = (560, 1100)

# 1. Dense arms at every placement, both rounds, three references.
for r in (1, 2):
    for rk, rf in REFS.items():
        for ph in (0, 1):
            job('g17c-r%d-%s-ph%d' % (r, rk, ph), [rf(r)] + [(f, 'r%d-f%d' % (r, f), P[ph::2]) for f in PROD],
                group='g17c', round=r, ref=rk)
        job('g17p-r%d-%s' % (r, rk), [rf(r)] + [(f, 'r%d-f%d' % (r, f), product_arm(f)) for f in PROD],
            group='g17p', round=r, ref=rk)
        for o in range(9):
            job('g13-r%d-%s-o%d' % (r, rk, o), [rf(r)] + [(f, 'r%d-f%d' % (r, f), P[o:o + 25:2]) for f in PROD],
                group='g13', round=r, ref=rk, offset=o)
        # Today's geometry: nine frames 75 apart, five offsets (the new rule and error alone).
        for o in range(5):
            job('g9x75-r%d-%s-o%d' % (r, rk, o), [rf(r)] + [(f, 'r%d-f%d' % (r, f), P[o:o + 41:5]) for f in PROD],
                group='g9x75', round=r, ref=rk, offset=o)
        # 11 frames 45 apart (a width read 1.5 times high).
        for o in range(3):
            job('g11x45-r%d-%s-o%d' % (r, rk, o), [rf(r)] + [(f, 'r%d-f%d' % (r, f), P[o:o + 31:3]) for f in PROD],
                group='g11x45', round=r, ref=rk, offset=o)

# 2. Drops from the dense arm (reference s0): each frame of f/5.6 left out, then 2 and 3 adjacent at the
# middle and the ends; also the reference's frames dropped.
for r in (1, 2):
    full = P[0::2]
    for k in range(17):
        a = [x for i, x in enumerate(full) if i != k]
        job('drop1-r%d-k%d' % (r, k), [ref_series(r, 0), (560, 'r%d-f560' % r, a), (1100, 'r%d-f1100' % r, full)],
            group='drop1', round=r)
    for name, ks in (('mid2', (8, 9)), ('mid3', (7, 8, 9)), ('lo3', (0, 1, 2)), ('hi3', (14, 15, 16)),
                     ('alt4', (2, 6, 10, 14))):
        a = [x for i, x in enumerate(full) if i not in ks]
        job('dropn-r%d-%s' % (r, name), [ref_series(r, 0), (560, 'r%d-f560' % r, a), (1100, 'r%d-f1100' % r, a)],
            group='dropn', round=r)
    rr = [x for i, x in enumerate(full) if i not in (7, 8, 9)]
    job('dropref-r%d-mid3' % r, [(800, 'r%d-f800' % r, rr), (560, 'r%d-f560' % r, full), (1100, 'r%d-f1100' % r, full)],
        group='dropref', round=r)

# 3. Shifted centres: the product's arm (17 at 30) centred half a sharp depth (60) low and high,
# truncated to the series (frames beyond it lost).
for r in (1, 2):
    for d in (-60, -30, 30, 60):
        arms = [(f, 'r%d-f%d' % (r, f), product_arm(f, centre=BUSIEST + OFFSET[f] + d)) for f in PROD]
        job('shift%+d-r%d' % (d, r), [ref_series(r, 0)] + arms, group='shift', round=r, shift=d)

# 4. Fewer tiles: the dense arms on a part of the frame (tile grid 74 x 49).
for r in (1, 2):
    for name, keep in (('left', {'x': [0, 37]}), ('right', {'x': [37, 74]}), ('top', {'y': [0, 25]}),
                       ('bottom', {'y': [25, 49]}), ('mod4', {'mod': 4, 'rem': 1}), ('mod8', {'mod': 8, 'rem': 3}),
                       ('centre', {'x': [24, 50], 'y': [14, 35]})):
        job('tiles-%s-r%d' % (name, r), [ref_series(r, 0)] + [(f, 'r%d-f%d' % (r, f), P[0::2]) for f in PROD],
            group='tiles', round=r, keep=keep)

# 5. Nulls: f/8 of round 2 (16 frames with the furnace running) as an arm, labelled as f/5.6 or f/11, against
# f/8 of round 1; and within one round, f/8's odd frames against its even frames.
for lab in (560, 1100, 710):
    for rk in ('s0', 'p1'):
        ref = REFS[rk](1)
        job('null-r2v1-as%d-%s' % (lab, rk), [ref, (lab, 'r2-f800', P[0::2])], group='null', ref=rk, label=lab)
        job('null-r2v1-as%d-%s-ph1' % (lab, rk), [ref, (lab, 'r2-f800', P[1::2])], group='null', ref=rk, label=lab)
    for r in (1, 2):
        job('null-in-r%d-as%d' % (r, lab), [ref_series(r, 0), (lab, 'r%d-f800' % r, P[1::2])], group='nullin',
            round=r, label=lab)
    job('null-r1vp1-as%d' % lab, [ref_p1(), (lab, 'r1-f800', P[0::2])], group='null', ref='p1', label=lab)

# 6. f/7.1 and f/6.3: alone and beside the product's arms.
for r in (1, 2):
    for rk, rf in REFS.items():
        for ph in (0, 1):
            job('f71-r%d-%s-ph%d' % (r, rk, ph), [rf(r), (710, 'r%d-f710' % r, P[ph::2])], group='f71', round=r, ref=rk)
            job('all4-r%d-%s-ph%d' % (r, rk, ph), [rf(r)] + [(f, 'r%d-f%d' % (r, f), P[ph::2]) for f in (560, 630, 710, 1100)],
                group='all4', round=r, ref=rk)
        for o in range(9):
            job('f71g13-r%d-%s-o%d' % (r, rk, o), [rf(r), (710, 'r%d-f710' % r, P[o:o + 25:2])], group='f71g13',
                round=r, ref=rk, offset=o)

# 7. Power: f/8 of round 1 blurred (planted) as the reference; the arms as captured.
for b in ('0.4', '0.7'):
    for ph in (0, 1):
        ref = (800, 'r1-f800-blur' + b, P[0::2])
        job('power-b%s-ph%d' % (b, ph), [ref] + [(f, 'r1-f%d' % f, P[ph::2]) for f in (560, 1100)], group='power', blur=b)
        job('power71-b%s-ph%d' % (b, ph), [ref, (710, 'r1-f710', P[ph::2])], group='power71', blur=b)
        job('power-all-b%s-ph%d' % (b, ph), [ref] + [(f, 'r1-f%d' % f, P[ph::2]) for f in (560, 710, 1100)],
            group='powerall', blur=b)
    # The arm blurred instead: f/8's own blurred frames labelled f/5.6 against f/8 (a planted loss).
    job('plantloss-b%s' % b, [ref_series(1, 0), (560, 'r1-f800-blur' + b, P[1::2])], group='plantloss', blur=b)

OUT.write_text(''.join(json.dumps(j) + '\n' for j in jobs))
print(len(jobs), 'jobs; p1 reference frames', len(P1), P1[0], P1[-1])
print('product f/5.6 arm', product_arm(560))
print('product f/11 arm', product_arm(1100))
