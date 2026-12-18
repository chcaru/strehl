"""Reviewer qf-review-survey, follow-up: the candidate geometries against a wrong planned width.

    python -I sim_geometry2.py DUMP_JSON
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from sim_geometry import read, line, REF, FLAG  # noqa: E402

print('\n# later pass, lens memory wrong by a factor m of the truth (126): reading, and what the reader keeps')
for k, n in ((3, 31), (4, 37), (4, 41)):
    for m in (0.5, 0.7, 1.0, 1.3, 1.5, 2.0):
        w = 126.0 * m
        r = read(60_990, w / k, n)
        keep = REF if (r['width'] is None or r['span_widths'] < FLAG) else r['width']
        print(line(f'w/{k} x {n}, memory {w:.0f} (m {m})', r), f'| kept {keep:.1f}')
    w = 118.0
    trail = []
    for _ in range(6):
        r = read(60_990, w / k, n)
        w = REF if (r['width'] is None or r['span_widths'] < FLAG) else r['width']
        trail.append(round(float(w), 1))
    print(f'w/{k} x {n} fixed point from 118: {trail}')
print('\n# first pass w0/4.5 x 55, seed far under the truth')
for f in (0.4, 0.5, 0.6):
    w0 = 126.0 * f
    print(line(f'seed {w0:.0f} (f {f}) spacing {w0 / 4.5:.1f} x 55', read(60_990, w0 / 4.5, 55)))
