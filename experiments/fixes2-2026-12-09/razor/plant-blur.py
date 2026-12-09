"""Control for the aperture reading (r1chroma.py): which way does sampling chroma move with blur? The
neutral plant of metrics.py (M1 group 48's four-shot green as a white scene at the real channel levels,
one member, Poisson-Gaussian noise at ISO 100) blurred by a Gaussian of b photosites (2-D, per plane)
before sampling; single-exposure chroma rms at sigma 2 in the bevel band, and the scene's fine energy
measured as r1chroma.py measures it. A colour that comes from sampling must FALL as blur rises; the
measured bevel colour ROSE with the f-number at matched fine energy.

  python plant-blur.py <m1.npz>
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import metrics  # noqa: E402
import rzlib  # noqa: E402

d = np.load(sys.argv[1])
pattern = [list(r) for r in d['pattern']]
rois = json.loads(str(d['rois']))
rng = np.random.default_rng(7)
for roi in ('bevel_a', 'bevel_b'):
    t, l, h, w = rois[roi]
    cf = [d['cfa_' + roi][48, m] for m in range(4)]
    raw = rzlib.four_shot_rgb(cf, pattern)
    mask = rzlib.bevel_mask((h - 4, w - 4), t, l)
    lv = [raw[i][mask].mean() / raw[1][mask].mean() for i in range(3)]
    mk = mask[2:-2, 2:-2].copy()
    mk[:8] = mk[-8:] = False
    mk[:, :8] = mk[:, -8:] = False
    for b in (0.0, 0.5, 1.0, 1.5, 2.0):
        G = ndimage.gaussian_filter(raw[1], b) if b > 0 else raw[1]
        scene = np.stack([G * lv[0], G, G * lv[2]])
        cfa = metrics.remosaic(scene, pattern, [(0, 0)], [(0.0, 0.0)], rng)[0]
        rgb = rzlib.single_rgb(cfa, pattern, 2.0)
        ch = rzlib.chroma(rgb, mk)
        (gy, gx), = rzlib.parity(pattern, 'G1')
        lat = cfa[gy::2, gx::2]
        hp = lat - ndimage.gaussian_filter(lat, 1.5)
        mkl = mask[gy::2, gx::2][:lat.shape[0], :lat.shape[1]]
        e = float((hp[mkl] ** 2).mean() / lat[mkl].mean() ** 2)
        print('%s plant blur %.1f px: fine energy %.4f, single-exposure chroma rms %.4f' % (roi, b, e, rzlib.chroma_rms(ch, mk)))
