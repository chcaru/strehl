"""Reviewer qf-review-survey, follow-up: planned dense clusters simulated on night 11's dump.

    python -I sim_geometry.py DUMP_JSON

A cluster of `count` frames `spacing` apart centred on `centre` is emulated by the long frame
nearest each lattice point (night 11 has long frames 45 apart, and 9 apart from 60,882 to
61,098); repeats are dropped. Its reading is the reader's step over those frames alone
(replay_step.py, the engine's port). Target: within 5 % of every long position's 125.8.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from replay_step import Data  # noqa: E402

D = Data(sys.argv[1])
LONGS = sorted(int(x) for x in D.longs)
REF = D.step(LONGS)['width']
FLAG = 6.0


def pick(centre, spacing, count):
    out = []
    for k in range(count):
        at = centre + (k - (count - 1) / 2) * spacing
        f = min(LONGS, key=lambda x: abs(x - at))
        if not out or out[-1] != f:
            if f not in out:
                out.append(f)
    return sorted(out)


def read(centre, spacing, count):
    pos = pick(centre, spacing, count)
    r = D.step(pos)
    gaps = sorted(b - a for a, b in zip(pos, pos[1:]))
    r['emulated'] = (len(pos), gaps[len(gaps) // 2] if gaps else 0, pos[-1] - pos[0])
    return r


def line(tag, r):
    n, gap, span = r['emulated']
    if r['width'] is None:
        return f'{tag}: no width ({n} frames, median gap {gap}, span {span})'
    off = 100 * (r['width'] / REF - 1)
    sw = r['span_widths']
    return (f"{tag}: {r['width']:.1f} ({off:+.1f} %) step {r['step']}; {n} frames at {gap}, span {span} "
            f"= {sw:.1f} of its widths{' -> FALLS BACK' if sw < FLAG else ''}")


print(f'every long position: {REF:.1f}; flag at {FLAG} widths')
CENTRES = [60_990, 59_500, 58_000]
print('\n# later pass (width known: w), spacing w/k, count N; w = 126 (the truth) and w = 120, 115, 135')
for w in (126.0, 120.0, 115.0, 135.0):
    for k, n in ((5, 25), (3, 25), (3, 31), (3, 37), (4, 37), (3, 43)):
        for c in CENTRES:
            print(line(f'w {w:.0f} spacing w/{k} = {w / k:.1f} x {n} at {c}', read(c, w / k, n)))

print('\n# first pass (seed w0 from the sweep, band 1.5), spacing w0/k, 55 frames; seed / truth f')
for f in (0.67, 0.8, 1.0, 1.25, 1.5, 2.0):
    w0 = 126.0 * f
    for k in (7.5, 4.5, 3.0):
        print(line(f'seed {w0:.0f} (f {f}) spacing w0/{k} = {w0 / k:.1f} x 55 at 60990', read(60_990, w0 / k, 55)))

print('\n# fixed point of repeated later passes: w(n+1) = reading at spacing w(n)/3 x N, from 118 and 135')
for n in (25, 31, 37):
    for start in (118.0, 135.0):
        w = start
        trail = [w]
        for _ in range(8):
            r = read(60_990, w / 3, n)
            if r['width'] is None or r['span_widths'] < FLAG:
                trail.append('fallback %.1f' % REF)
                w = REF
            else:
                w = r['width']
                trail.append(round(w, 1))
        print(f'N {n} from {start:.0f}: {trail}')
