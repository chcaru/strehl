"""qf-hotsites: everything a switched-on export changed against the switched-off one, both full-size HDR AVIFs.

    python changed.py <off avif> <on avif> <hot-sites.txt> <warp map> <cover> <out json> <out npz>

A pixel counts as changed when any channel moved by more than 2 PQ code values of 1023 (one is the coder's own rounding).
Changed pixels are joined into places (8-connected). A place is `on a path` when a mapped site's path passes within 3 px
of one of its pixels. The placebo is the same count with every path moved by (37, -23) px. Ground: the median light round
the place is under 0.02 nits."""
import json
import pathlib
import sys

import imagecodecs
import numpy as np
from scipy import ndimage as ndi

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pairs
import paths

code = lambda p: imagecodecs.avif_decode(pathlib.Path(p).read_bytes()).astype(np.int16)        # noqa: E731
A, B = code(sys.argv[1]), code(sys.argv[2])
d = np.abs(A - B).max(-1)
H, W = d.shape
S = np.loadtxt(sys.argv[3], skiprows=2, ndmin=2)
X, Y = paths.forward(S[:, 0], S[:, 1], paths.placements(sys.argv[4]), float(sys.argv[5]))


def near(dx, dy):
    m = np.zeros((H, W), bool)
    x, y = np.rint(X + dx).astype(int).ravel(), np.rint(Y + dy).astype(int).ravel()
    ok = (x >= 0) & (x < W) & (y >= 0) & (y < H)
    m[y[ok], x[ok]] = True
    return ndi.binary_dilation(m, iterations=3)


on, off_path = near(0, 0), near(37, -23)
m = d > 2
lab, n = ndi.label(m, np.ones((3, 3)))
idx = np.arange(1, n + 1)
big = ndi.maximum(d, lab, idx)
px = ndi.sum(m, lab, idx)
hit, placebo = ndi.maximum(on, lab, idx) > 0, ndi.maximum(off_path, lab, idx) > 0
c = np.array(ndi.center_of_mass(m, lab, idx))
a, b = pairs.load(sys.argv[1]).max(-1), pairs.load(sys.argv[2]).max(-1)
q = np.clip(np.rint(c).astype(int), 6, [H - 7, W - 7])
around = np.array([np.median(a[y - 6:y + 7, x - 6:x + 7]) for y, x in q])
diff = np.array(ndi.maximum(np.abs(a - b), lab, idx))
g = around < .02
rec = dict(pixels_changed=int(m.sum()), share=float(m.mean()), pixels_any=int((d > 0).sum()), places=int(n),
           on_a_path=int(hit.sum()), placebo_paths=int(placebo.sum()), path_area_share=float(on.mean()),
           ground=int(g.sum()), animal=int((~g).sum()),
           by_code_change={str(t): [int(((big > t) & g).sum()), int(((big > t) & ~g).sum())] for t in (2, 5, 10, 20, 50, 100)},
           by_nits={str(t): [int(((diff > t) & g).sum()), int(((diff > t) & ~g).sum())] for t in (.02, .1, .5, 1, 5, 20)},
           off_path_over_10_codes=int(((big > 10) & ~hit).sum()), sites=len(S))
print(json.dumps(rec, indent=1))
json.dump(rec, open(sys.argv[6], 'w', newline='\n'), indent=1)
np.savez(sys.argv[7], x=c[:, 1], y=c[:, 0], codes=big, px=px, hit=hit, around=around, nits=diff)
