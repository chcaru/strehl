"""Colour of the light just outside the silhouette: for an export (PQ AVIF or web PNG), the mean linear R, G, B
(Rec.2020, nits) of pixels at 1-2, 3-4, 5-8, 9-16, 17-32 px from anything over 1 nit, and B/G and R/G per bin.
A neutral glow keeps B/G and R/G near the subject's own; a blue or red rim lifts one of them.
python -I rimcolour.py <a.avif>... ; --control plants a blue rim."""
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from atlas import load_avif, pq_to_rel, rel_to_pq, Y2020, REF_NITS  # noqa: E402

BINS = [(1, 2), (3, 4), (5, 8), (9, 16), (17, 32)]


def rim(lin):
    y = (lin @ Y2020) * REF_NITS
    d = ndi.distance_transform_edt(~(y > 1.0))
    inside = ndi.binary_erosion(y > 1.0, iterations=3)
    s = lin[inside].mean(axis=0) * REF_NITS
    out = [('subject', s)]
    for a, b in BINS:
        m = (d >= a) & (d <= b)
        out.append(('%d-%d px' % (a, b), lin[m].mean(axis=0) * REF_NITS))
    return out


def show(name, out):
    print(name + ' | ' + ' | '.join('%s R %.3f G %.3f B %.3f B/G %.2f R/G %.2f' % (k, *v, v[2] / max(v[1], 1e-9),
                                                                              v[0] / max(v[1], 1e-9)) for k, v in out),
          flush=True)


if sys.argv[1] == '--control':
    lin = np.zeros((400, 400, 3), np.float32)
    lin[100:300, 100:300] = 0.5
    d = ndi.distance_transform_edt(lin[..., 1] == 0)
    show('neutral glow', rim(lin + (0.002 * np.exp(-d / 4))[..., None] * (d > 0)[..., None]))
    blue = lin.copy()
    blue[..., 2] += 0.004 * np.exp(-d / 4) * (d > 0)
    show('planted blue rim', rim(blue))
    sys.exit()
for p in sys.argv[1:]:
    show(pathlib.Path(p).name, rim(pq_to_rel(load_avif(p))))
