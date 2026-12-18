"""Colour spill across the silhouette: per channel, the mean light at 4-8 px outside the subject (over 1 nit)
over the mean at 1-3 px inside it; then the blue and red spill relative to green's. 1.0 means the light falls
off equally in every channel; 2.0 means that channel's halo carries twice green's share. Also per image
quadrant, to tell a radial (lateral CA) pattern from an everywhere (axial) one.
python -I rimspill.py <a.avif>... ; --control plants a blue halo."""
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from atlas import load_avif, pq_to_rel, Y2020, REF_NITS  # noqa: E402


def spill(lin):
    y = (lin @ Y2020) * REF_NITS
    m = y > 1.0
    dout = ndi.distance_transform_edt(~m)
    din = ndi.distance_transform_edt(m)
    out = (dout >= 4) & (dout <= 8)
    inn = (din >= 1) & (din <= 3)
    H, W = y.shape
    res = {}
    for name, sel in (('all', np.ones_like(m)),
                      ('left', np.zeros_like(m)), ('right', np.zeros_like(m)),
                      ('top', np.zeros_like(m)), ('bottom', np.zeros_like(m))):
        if name == 'left':
            sel[:, :W // 3] = True
        elif name == 'right':
            sel[:, 2 * W // 3:] = True
        elif name == 'top':
            sel[:H // 3] = True
        elif name == 'bottom':
            sel[2 * H // 3:] = True
        o = lin[out & sel].mean(axis=0)
        i = lin[inn & sel].mean(axis=0)
        r = o / np.maximum(i, 1e-9)
        res[name] = (r[2] / r[1], r[0] / r[1], int((out & sel).sum()))
    return res


def show(name, res):
    print(name + ' | ' + ' | '.join('%s blue/green spill %.2f red/green %.2f (n %d)' % (k, *v) for k, v in res.items()),
          flush=True)


if sys.argv[1] == '--control':
    lin = np.zeros((600, 600, 3), np.float32)
    lin[200:400, 200:400] = 0.5
    d = ndi.distance_transform_edt(lin[..., 1] == 0)
    halo = (0.004 * np.exp(-d / 4) * (d > 0))[..., None]
    show('neutral halo', spill(lin + halo))
    b = lin + halo
    b[..., 2] += 0.004 * np.exp(-d / 4) * (d > 0)
    show('planted blue halo x2', spill(b))
    sys.exit()
for p in sys.argv[1:]:
    show(pathlib.Path(p).name, spill(pq_to_rel(load_avif(p))))
