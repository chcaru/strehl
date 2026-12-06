"""A6: compare two in-focus solves (STREHL_ALIGN_INFOCUS_REPORT dirs), old mask reading against shifted.

  python a6-compare.py <report dir A> <report dir B> --size W H [--out result.json]

1. Placement: per frame, the displacement between the two tracks at the plane's four corners and
   rms over a 9 x 9 grid of the plane (centred coordinates, plane px), (g + i rot) q + t.
2. Tiles: the same (i, j, tx, ty) measured in both: how many moved by more than 0.05 px, and where
   (radius from the centre, span), against all tiles.
3. Cross score: each arm's track on each arm's kept, scored (held-out parity) tiles, median and 90th
   percentile of |measured - predicted| by span. The tracks are the final fits (all tiles), so this
   is a diagnostic, not a held-out census; the engine's own census line is that.

What can fool it: tiles measured in one arm only are left out of 2; the tracks are gauge-fixed at the
same reference frame, so a common offset cannot appear.
"""
import csv
import json
import math
import pathlib
import sys

import numpy as np


def tracks(d):
    rows = list(csv.DictReader(open(pathlib.Path(d) / 'infocus-tracks.csv')))
    return np.array([[float(r['g']), float(r['rot']), float(r['tx']), float(r['ty'])] for r in rows])


def tiles(d):
    out = {}
    for r in csv.DictReader(open(pathlib.Path(d) / 'infocus-tiles.csv')):
        key = (int(r['i']), int(r['j']), int(r['tx']), int(r['ty']))
        out[key] = dict(px=float(r['px']), py=float(r['py']), dx=float(r['dx']), dy=float(r['dy']),
                        kept=r['kept'] == '1', scored=r['scored'] == '1')
    return out


def place(t, k, q):
    g, rot, tx, ty = t[k]
    return complex(1.0 + g, rot) * q + complex(tx, ty)


def predict(t, i, j, p):
    # p in frame i's centred coordinates; back to the reference, then into frame j.
    g, rot, tx, ty = t[i]
    q = (p - complex(tx, ty)) / complex(1.0 + g, rot)
    return place(t, j, q) - p


def main():
    a, b = sys.argv[1], sys.argv[2]
    w = float(sys.argv[sys.argv.index('--size') + 1])
    h = float(sys.argv[sys.argv.index('--size') + 2])
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else None
    ta, tb = tracks(a), tracks(b)
    corners = [complex(x, y) for x in (-w / 2, w / 2) for y in (-h / 2, h / 2)]
    grid = [complex(x, y) for x in np.linspace(-w / 2, w / 2, 9) for y in np.linspace(-h / 2, h / 2, 9)]
    corner = [max(abs(place(ta, k, q) - place(tb, k, q)) for q in corners) for k in range(len(ta))]
    rms = [math.sqrt(np.mean([abs(place(ta, k, q) - place(tb, k, q)) ** 2 for q in grid]))
           for k in range(len(ta))]
    res = {'frames': len(ta), 'corner_max_px': max(corner), 'corner_median_px': float(np.median(corner)),
           'rms_max_px': max(rms), 'rms_median_px': float(np.median(rms)),
           'worst_frames': sorted(range(len(ta)), key=lambda k: -corner[k])[:5]}
    print(f"placement: corner max {res['corner_max_px']:.4f} px, median {res['corner_median_px']:.4f}; "
          f"rms max {res['rms_max_px']:.4f}, median {res['rms_median_px']:.4f}; worst frames {res['worst_frames']}")

    ma, mb = tiles(a), tiles(b)
    common = [k for k in ma if k in mb]
    moved = [k for k in common if math.hypot(ma[k]['dx'] - mb[k]['dx'], ma[k]['dy'] - mb[k]['dy']) > 0.05]
    radius = lambda k: math.hypot(ma[k]['px'], ma[k]['py'])
    half_diag = math.hypot(w / 2, h / 2)
    res['tiles'] = {'a': len(ma), 'b': len(mb), 'common': len(common), 'moved_005': len(moved),
                    'moved_median_radius': float(np.median([radius(k) / half_diag for k in moved])) if moved else None,
                    'all_median_radius': float(np.median([radius(k) / half_diag for k in common])),
                    'moved_median_span': float(np.median([k[1] - k[0] for k in moved])) if moved else None,
                    'all_median_span': float(np.median([k[1] - k[0] for k in common])),
                    'kept_changed': sum(ma[k]['kept'] != mb[k]['kept'] for k in common)}
    t = res['tiles']
    print(f"tiles: {t['a']} / {t['b']} measured, {t['common']} in both; {t['moved_005']} moved > 0.05 px "
          f"(median radius {t['moved_median_radius']} of the half-diagonal, against {t['all_median_radius']:.3f}; "
          f"median span {t['moved_median_span']}, against {t['all_median_span']}); keep changed on {t['kept_changed']}")

    res['cross'] = {}
    for tname, tr in (('A', ta), ('B', tb)):
        for mname, m in (('A', ma), ('B', mb)):
            by = {}
            for (i, j, _, _), v in m.items():
                if not (v['kept'] and v['scored']):
                    continue
                p = complex(v['px'], v['py'])
                r = abs(complex(v['dx'], v['dy']) - predict(tr, i, j, p))
                by.setdefault(j - i, []).append(r)
            row = {s: (float(np.median(r)), float(np.percentile(r, 90)), len(r)) for s, r in sorted(by.items())}
            res['cross'][f'track {tname} on tiles {mname}'] = row
            print(f"track {tname} on tiles {mname}: " + '; '.join(
                f"span {s} {m50:.3f}/{m90:.3f} px ({n})" for s, (m50, m90, n) in row.items()))
    if out:
        pathlib.Path(out).write_text(json.dumps(res, indent=1, default=str))


main()
