"""Reviewer qf-review-survey, follow-up: night 11 planned at the default 45 with no seed (the grid
thinned by the fit): the fall-back's reading over every long position, old plan against new.

    python -I sim_default.py DUMP_JSON
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from sim_geometry import D, LONGS, REF, pick  # noqa: E402


def lattice(lo, hi, spacing):
    out, at = [], lo
    while at <= hi:
        f = min(LONGS, key=lambda x: abs(x - at))
        if f not in out:
            out.append(f)
        at += spacing
    return out


for name, grid, count, cs in (('old: grid 56.2, cluster 25 x 9', 56.2, 25, 9.0),
                              ('new: grid 67.5, cluster 41 x 11.25', 67.5, 41, 11.25)):
    pos = sorted(set(lattice(LONGS[0], LONGS[-1], grid)) | set(pick(60_990, cs, count)))
    c = D.step(pick(60_990, cs, count))
    r = D.step(pos)
    print(f"{name}: cluster {c['width']} span {c['span_widths']}; every long {len(pos)} frames: "
          f"{r['width']:.1f} ({100 * (r['width'] / REF - 1):+.1f} %) step {r['step']}")
