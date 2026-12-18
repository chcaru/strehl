"""Ground light against distance from the subject (pixels over 1 nit; distance in px):
python -I profile.py <a.avif> [<x0> <y0> <x1> <y1>]... bins 1-2,3-4,5-8,9-16,17-32,33-64,65-128 px: mean nits,
share of pixels above code 0. Control: --control (a planted exp(-d/8) collar of 0.5 nits)."""
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from atlas import pq_to_rel, load_avif, Y2020, REF_NITS, rel_to_pq  # noqa: E402

BINS = [(1, 2), (3, 4), (5, 8), (9, 16), (17, 32), (33, 64), (65, 128)]


def prof(code, box=None):
    if box:
        x0, y0, x1, y1 = box
        code = code[y0:y1, x0:x1]
    y = (pq_to_rel(code) @ Y2020) * REF_NITS
    d = ndi.distance_transform_edt(~(y > 1.0))
    nz = code.max(axis=2) > 0
    out = []
    for a, b in BINS:
        m = (d >= a) & (d <= b)
        out.append((y[m].mean() if m.any() else np.nan, nz[m].mean() if m.any() else np.nan, int(m.sum())))
    return out


def show(name, out):
    print('%-40s ' % name + ' | '.join('%d-%d px %.3f nits nz %.2f' % (a, b, v, z) for (a, b), (v, z, n) in zip(BINS, out)),
          flush=True)


if sys.argv[1] == '--control':
    y = np.zeros((600, 600), np.float32)
    y[200:400, 200:400] = 50.0
    d = ndi.distance_transform_edt(y == 0)
    for name, extra in (('keyed, no collar', 0), ('planted 0.5 nit exp(-d/8) collar', 1)):
        v = y + extra * 0.5 * np.exp(-d / 8) * (d > 0)
        code = np.round(rel_to_pq(np.repeat((v / REF_NITS)[..., None], 3, axis=2))).astype(np.uint16)
        show(name, prof(code))
    sys.exit()
p = sys.argv[1]
code = load_avif(p)
boxes = [tuple(int(v) for v in sys.argv[i:i + 4]) for i in range(2, len(sys.argv), 4)] or [None]
for b in boxes:
    show('%s %s' % (pathlib.Path(p).name, b or 'whole'), prof(code, b))
