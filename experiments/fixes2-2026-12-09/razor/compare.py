"""Does the pipeline add bevel chroma? Each render arm's linear master (BT.709, D65) against the plain
four-shot assembly of the RAWs (camera RGB, no pipeline) at the bevel's focus.

  python compare.py <m1.npz> <out.json> <arm tag> [<arm tag> ...]

Per ROI (bevel_a, bevel_b; reference groups at the bevel's focus) and arm:
- the master crop registered to the four-shot green by phase correlation (the master sits on the
  reference frame's grid, scaled 0.9941);
- a 3x3 linear map M fitted (least squares, both smoothed at sigma 2) from camera RGB to the master
  over the bevel mask: what a pure colour transform would make of the RAW's colour;
- chroma rms (ln R/G, ln B/G, mask mean removed) of the master and of M x four-shot, at sigma 2 and at
  sigma 0.7 (near native); their ratio (1 = the pipeline adds nothing a linear colour transform
  does not); the default arm's M applied to every arm, so arms are compared through one transform;
- the same on the PLA crop (a dark, nearly neutral control).
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage
from skimage.registration import phase_cross_correlation

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rzlib  # noqa: E402

OUT = pathlib.Path('C:/strehl-scratch/sw/fix2-razor/out')
REF_GROUP = {'bevel_a': 48, 'bevel_b': 48, 'pla': 28}   # bevel: plane 25; PLA: plane 15 (the reference)


def lnch(rgb, mask, sigma):
    s = [ndimage.gaussian_filter(np.maximum(c, 1e-6), sigma) if sigma > 0 else np.maximum(c, 1e-6) for c in rgb]
    a, b = np.log(s[0] / s[1]), np.log(s[2] / s[1])
    return a - a[mask].mean(), b - b[mask].mean()


def main():
    npz, out = sys.argv[1], sys.argv[2]
    arms = sys.argv[3:]
    d = np.load(npz)
    pattern = [list(r) for r in d['pattern']]
    rois = json.loads(str(d['rois']))
    rows = []
    Mdef = {}
    for roi in ('bevel_a', 'bevel_b', 'pla'):
        t, l, h, w = rois[roi]
        gi = REF_GROUP[roi]
        cfa = d['cfa_' + roi][gi]
        cam = rzlib.four_shot_rgb([cfa[m] for m in range(4)], pattern)   # (3, h-4, w-4) at active (t+2, l+2)
        if roi.startswith('bevel'):
            mask = rzlib.bevel_mask((h - 4, w - 4), t, l)
        else:
            mask = np.ones((h - 4, w - 4), bool)
        mask[:24] = mask[-24:] = False
        mask[:, :24] = mask[:, -24:] = False
        for arm in arms:
            f = OUT / arm / 'master.tiff'
            if not f.exists():
                print('missing', f)
                continue
            mm = tifffile.memmap(str(f))
            M0 = 48
            big = np.asarray(mm[t + 2 - M0:t + h - 2 + M0, l + 2 - M0:l + w - 2 + M0]).astype(np.float64).transpose(2, 0, 1)
            # register: master green vs four-shot green (both normalised)
            gm = big[1][M0:-M0, M0:-M0]
            shift, _, _ = phase_cross_correlation(cam[1] / cam[1].mean(), gm / gm.mean(), upsample_factor=20, normalization=None)
            # cam(p) ~ master(p - shift): sample the master at p - shift
            yy, xx = np.mgrid[0:h - 4, 0:w - 4].astype(np.float64)
            mast = np.stack([ndimage.map_coordinates(big[c], [yy + M0 - shift[0], xx + M0 - shift[1]], order=3, mode='nearest')
                             for c in range(3)])
            cs = np.stack([ndimage.gaussian_filter(c, 2.0) for c in cam])
            ms = np.stack([ndimage.gaussian_filter(c, 2.0) for c in mast])
            X = cs[:, mask].T
            Y = ms[:, mask].T
            M, *_ = np.linalg.lstsq(X, Y, rcond=None)
            M = M.T
            if arm == arms[0]:
                Mdef[roi] = M
            fit_r2 = 1 - ((Y - X @ M.T) ** 2).sum() / ((Y - Y.mean(0)) ** 2).sum()
            row = {'roi': roi, 'arm': arm, 'group': gi, 'shift': [float(s) for s in shift], 'M': M.tolist(), 'fit_r2': float(fit_r2)}
            for sig in (2.0, 0.7):
                mapped = np.einsum('ij,jhw->ihw', Mdef[roi], cam)
                mapped_own = np.einsum('ij,jhw->ihw', M, cam)
                cm = lnch(mast, mask, sig)
                cc = lnch(mapped, mask, sig)
                co = lnch(mapped_own, mask, sig)
                row['s%.1f' % sig] = {'master': rzlib.chroma_rms(cm, mask), 'cam_through_default_M': rzlib.chroma_rms(cc, mask),
                                      'cam_through_own_M': rzlib.chroma_rms(co, mask), 'cam_raw': rzlib.chroma_rms(lnch(cam, mask, sig), mask),
                                      'corr_master_vs_cam': rzlib.corr(cm, cc, mask)}
            rows.append(row)
            s2, s07 = row['s2.0'], row['s0.7']
            print('%-8s %-16s shift %s fitR2 %.3f | s2: master %.3f camM %.3f (own %.3f, cam raw %.3f) ratio %.3f corr %.3f'
                  ' | s0.7: master %.3f camM %.3f ratio %.3f corr %.3f' % (
                      roi, arm, np.round(shift, 2).tolist(), fit_r2, s2['master'], s2['cam_through_default_M'],
                      s2['cam_through_own_M'], s2['cam_raw'], s2['master'] / s2['cam_through_default_M'], s2['corr_master_vs_cam'],
                      s07['master'], s07['cam_through_default_M'], s07['master'] / s07['cam_through_default_M'],
                      s07['corr_master_vs_cam']), flush=True)
        print('  default M', roi, np.round(Mdef.get(roi, np.zeros((3, 3))), 3).tolist())
    pathlib.Path(out).write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    main()
