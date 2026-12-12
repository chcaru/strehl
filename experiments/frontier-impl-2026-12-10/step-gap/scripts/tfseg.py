"""Lane step-gap: through-focus of each segment on the dense stack's single planes (first shots, quad grid).

  python -I tfseg.py <structures.json> <out.json>

Planes: planes/dense/NNN.npy (decode_planes.py: green, quarter resolution). Each plane is registered to the dense
render (green binned 2 x 2) by phase correlation of a 320 x 320 quad window about the segment (upsample 10); the
segment (halved to quad px) is sampled there with seg.sample (H = 6 quad px) along the structure's centre line as
fitted on the dense render (seg.py's smoothed centres, halved), so every plane is read at the same structure and a
neighbour coming into focus cannot capture the ridge. Per plane: the profiles averaged along the segment; background =
mean of |offset| >= 5 quad px; "sharpness" = the centre sample over the sum within 3 quad px (about
1 / (sqrt(2 pi) sigma) for a Gaussian line of sigma over a pixel). Per-profile fits are no longer used.
Best focus z*: the plane of greatest averaged sharpness, refined by a parabola through it and its two neighbours
(focus units). Also reported: the sharpness curve's width (focus units where sharpness stays above 0.9 of its peak).
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from skimage.registration import phase_cross_correlation

sys.path.insert(0, 'C:/strehl-scratch/impl/step-gap/scripts')
from seg import sample, H as HF  # noqa: E402
from thin import fit_profile  # noqa: E402

SCR = pathlib.Path('C:/strehl-scratch/impl/step-gap')
P = SCR / 'planes' / 'dense'
W = 160


def main(spec_path, out_path, centres_path):
    spec = json.loads(pathlib.Path(spec_path).read_text())
    m = tifffile.imread(str(SCR / 'out' / 'dense-nr' / 'master.tiff'), maxworkers=4)[..., 1].astype(np.float32)
    mq = m[:m.shape[0] // 2 * 2, :m.shape[1] // 2 * 2].reshape(m.shape[0] // 2, 2, m.shape[1] // 2, 2).mean((1, 3))
    del m
    targets = json.loads((P / 'targets.json').read_text())
    planes = [np.load(P / ('%03d.npy' % r['k']), mmap_mode='r') for r in targets]
    zs = np.array([r['target'] for r in targets], float)
    C = json.loads(pathlib.Path(centres_path).read_text())
    out = {}
    for name, s in spec.items():
        cen_full = np.array(C[name])
        y0, x0, y1, x1 = [v / 2 for v in s['seg']]
        cy, cx = int((y0 + y1) / 2), int((x0 + x1) / 2)
        cy, cx = max(cy, W), max(cx, W)
        a = mq[cy - W:cy + W, cx - W:cx + W]
        sig, sharp = [], []
        n_q = None
        for pl in planes:
            b = np.asarray(pl[cy - W:cy + W, cx - W:cx + W], np.float32)
            sh, _, _ = phase_cross_correlation(a - a.mean(), b - b.mean(), upsample_factor=10, normalization=None)
            img = np.asarray(pl[cy - W - 8:cy + W + 8, cx - W - 8:cx + W + 8], np.float32)
            seg = [y0 - (cy - W - 8), x0 - (cx - W - 8), y1 - (cy - W - 8), x1 - (cx - W - 8)]
            L = int(np.hypot(y1 - y0, x1 - x0))
            cq = np.interp(np.arange(L) * 2.0, np.arange(len(cen_full)), cen_full) / 2.0
            prof = s['sign'] * sample(img, seg, H=6, centres=cq, shift=(-sh[0], -sh[1]))
            avg = prof.mean(0)
            oo = np.arange(-6, 7)
            v = avg - avg[np.abs(oo) >= 5].mean()
            integ = v[np.abs(oo) <= 3].sum()
            sharp.append(float(v[6] / integ) if integ > 0 else float('nan'))
            sig.append(float('nan'))
        sh_ = np.array(sharp)
        k = int(np.nanargmax(sh_))
        z = zs[k]
        if 0 < k < len(zs) - 1 and np.all(np.isfinite(sh_[k - 1:k + 2])):
            y_ = sh_[k - 1:k + 2]
            den = y_[0] - 2 * y_[1] + y_[2]
            if den < 0:
                z = zs[k] + 0.5 * (y_[0] - y_[2]) / den * (zs[1] - zs[0])
        above = zs[sh_ >= 0.9 * sh_[k]]
        out[name] = dict(seg=s['seg'], kind=s.get('kind'), over=s.get('over'), z_best=float(z), k_best=k,
                         sharp_peak=float(sh_[k]), width90=[float(above.min()), float(above.max())],
                         sigma_at_best=sig[k], sharp=sharp, sigma=sig, z=zs.tolist())
        print('%s %-5s %-6s z* %.1f (plane %d) sharp %.3f; within 0.9 of peak %d..%d; sigma there %.2f quad px' % (
            name, s.get('kind'), s.get('over'), z, k, sh_[k], above.min(), above.max(), sig[k]), flush=True)
    pathlib.Path(out_path).write_text(json.dumps(out) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
