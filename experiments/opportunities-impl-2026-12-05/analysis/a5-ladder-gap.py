"""A5's precondition: how far the ordinary (ladder) map is from the in-focus map, per frame.

  python a5-ladder-gap.py <report dir> --size W H

The in-focus masks are built from the ladder's placements (8 px cells). Where the two maps differ
by well under a cell everywhere, rebuilding the masks from the in-focus map changes few cells and
a second pass cannot move much. Reads infocus-tracks.csv (both maps, centred plane px), prints per
frame the largest displacement over a 9 x 9 grid of the plane, relative to the reference frame's
own difference (the two maps are gauge-fixed differently, so the reference's offset is removed).
"""
import csv
import pathlib
import sys

import numpy as np

d = pathlib.Path(sys.argv[1])
w = float(sys.argv[sys.argv.index('--size') + 1])
h = float(sys.argv[sys.argv.index('--size') + 2])
rows = list(csv.DictReader(open(d / 'infocus-tracks.csv')))
grid = np.array([complex(x, y) for x in np.linspace(-w / 2, w / 2, 9) for y in np.linspace(-h / 2, h / 2, 9)])


def place(r, prefix, q):
    g, rot = float(r[prefix + 'g']), float(r[prefix + 'rot'])
    return complex(1.0 + g, rot) * q + complex(float(r[prefix + 'tx']), float(r[prefix + 'ty']))


# Each map maps reference -> frame; compare where a reference point lands in each frame under the
# two maps, after taking out the mean difference over all frames at each grid point (the two maps
# need not share a gauge).
diff = np.array([[place(r, 'ladder_', q) - place(r, '', q) for q in grid] for r in rows])
diff -= diff.mean(axis=0, keepdims=True)
gap = np.abs(diff).max(axis=1)
print(f"{d.name}: {len(rows)} frames; ladder vs in-focus, largest over the plane: median {np.median(gap):.2f} px, "
      f"90th {np.percentile(gap, 90):.2f}, max {gap.max():.2f} (frame {int(gap.argmax())}); "
      f"frames over one 8 px cell: {int((gap > 8).sum())}, over half a cell: {int((gap > 4).sum())}")
