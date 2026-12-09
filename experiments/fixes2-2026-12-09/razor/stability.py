"""Is the bevel's colour a property of the object? Chroma maps (four-shot, sigma 2) compared between
groups: through focus, across exposure rungs at the same plane, and across captures (M1 against E1,
75 minutes apart, ISO 100 against 3200). Each map is registered to the reference group's by the
integer+subpixel shift of the four-shot green (phase correlation), then the chroma correlation is read
inside the reference's bevel mask (eroded by the shift). Also the chroma split into a coarse part
(Gaussian sigma 8) and a fine part (sigma 2 minus sigma 8).

  python stability.py <ref.npz> <ref group> <out.json> [<other.npz> ...]
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage
from skimage.registration import phase_cross_correlation

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rzlib  # noqa: E402


_CACHE = {}


def maps(d, roi, gi, pattern, sigma):
    key = (id(d), roi)
    if key not in _CACHE:
        _CACHE[key] = d['cfa_' + roi]   # np.load reads the whole array on every access: once per ROI
    cf = [_CACHE[key][gi, m] for m in range(4)]
    raw = rzlib.four_shot_rgb(cf, pattern)
    return raw, [ndimage.gaussian_filter(c, sigma) for c in raw]


def lnchroma(rgb):
    R, G, B = [np.maximum(c, 1.0) for c in rgb]
    return np.log(R / G), np.log(B / G)


def main():
    ref_path, ref_gi, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    others = sys.argv[4:] or [ref_path]
    dr = np.load(ref_path)
    pattern = [list(r) for r in dr['pattern']]
    rois = json.loads(str(dr['rois']))
    rows = []
    for roi in ('bevel_a', 'bevel_b'):
        t, l, h, w = rois[roi]
        mask = rzlib.bevel_mask((h - 4, w - 4), t, l)
        rraw, rs = maps(dr, roi, ref_gi, pattern, 2.0)
        rch = lnchroma(rs)
        rch8 = lnchroma([ndimage.gaussian_filter(c, 8.0) for c in rraw])
        for path in others:
            d = np.load(path)
            table = json.loads(str(d['table']))
            for gi, g in enumerate(table):
                raw, s = maps(d, roi, gi, pattern, 2.0)
                shift, _, _ = phase_cross_correlation(rraw[1][16:-16, 16:-16], raw[1][16:-16, 16:-16],
                                                      upsample_factor=20, normalization=None)
                # ref(p) ~ other(p - shift): bring the other onto the ref grid
                sh = [ndimage.shift(c, shift, order=3, mode='nearest') for c in s]
                sh8 = [ndimage.shift(ndimage.gaussian_filter(c, 8.0), shift, order=1, mode='nearest') for c in raw]
                ch = lnchroma(sh)
                ch8 = lnchroma(sh8)
                mk = mask.copy()
                m = int(np.ceil(np.abs(shift).max())) + 12
                mk[:m] = mk[-m:] = False
                mk[:, :m] = mk[:, -m:] = False
                def c(a, b):
                    a = (a[0] - a[0][mk].mean(), a[1] - a[1][mk].mean())
                    b = (b[0] - b[0][mk].mean(), b[1] - b[1][mk].mean())
                    return rzlib.corr(a, b, mk), rzlib.chroma_rms(b, mk)
                full, rms = c(rch, ch)
                coarse, rms8 = c(rch8, ch8)
                fine, rmsf = c((rch[0] - rch8[0], rch[1] - rch8[1]), (ch[0] - ch8[0], ch[1] - ch8[1]))
                row = {'roi': roi, 'file': pathlib.Path(path).name, 'gi': gi, 'plane': g['plane'], 'tier': g['tier'],
                       'shutter': g['shutter'], 'iso': g['iso'], 'target': g['target'], 'shift': [float(x) for x in shift],
                       'corr': full, 'corr_coarse': coarse, 'corr_fine': fine, 'rms': rms, 'rms_coarse': rms8, 'rms_fine': rmsf}
                rows.append(row)
                print('%s %s g%02d p%02d %-9s %.3fs iso%s shift %s | corr %.3f coarse %.3f fine %.3f | rms %.3f coarse %.3f fine %.3f' % (
                    roi, row['file'], gi, g['plane'], g['tier'], g['shutter'], g['iso'], np.round(shift, 1).tolist(),
                    full, coarse, fine, rms, rms8, rmsf), flush=True)
    pathlib.Path(out).write_text(json.dumps(rows, indent=0))


if __name__ == '__main__':
    main()
