"""Lane p4-proto, step 1: the member positions the prototype's arms (b) and (c) used, tile by tile, against
memberstack.py's whole-frame positions.

  python -X faulthandler positions.py <out.json>

For every group and textured tile: d0 (memberstack, whole frame), the per-tile refinement before its 0.35
gate (what phase correlation returned) and after it (what the arms used), and which members fell back.
"""
import json
import sys

import numpy as np

from common_p4 import ea, SCR


def refine_raw(crops):
    """ea.refine without the gate: the phase-correlation answer for members 2-4, photosites (y, x)."""
    from skimage.registration import phase_cross_correlation
    H2 = ea.H2
    f = np.fft.fftfreq(H2)
    fr = np.hypot(f[:, None], f[None, :])
    bpb = ((fr > 0.06) & (fr < 0.30)).astype(float)
    wb = np.hanning(H2)[:, None] * np.hanning(H2)[None, :]
    bins = [c[0::2, 0::2] + c[1::2, 0::2] + c[0::2, 1::2] + c[1::2, 1::2] for c in crops]
    ref = np.fft.ifft2(np.fft.fft2((bins[0] - bins[0].mean()) * wb) * bpb).real
    d = np.zeros((4, 2))
    for k in (1, 2, 3):
        mov = np.fft.ifft2(np.fft.fft2((bins[k] - bins[k].mean()) * wb) * bpb).real
        s, _, _ = phase_cross_correlation(ref, mov, upsample_factor=200, normalization=None)
        d[k] = 2 * np.array(s, float)
    return d


def main():
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    pos = ea.load_positions()
    tex = [t for t, k in enumerate(meta['kind']) if k == 'textured']
    out = {'tex': tex, 'groups': []}
    for gi in range(meta['groups']):
        crops = np.load(SCR / 'crops' / ('g%02d.npy' % gi))
        d0 = pos[gi]
        rec = {'d0': d0.tolist(), 'tiles': []}
        for t in tex:
            cr = [np.asarray(c, float) for c in crops[t]]
            m0 = cr[0].mean()
            cr = [c * (m0 / c.mean()) for c in cr]
            raw = refine_raw(cr)
            used = ea.refine(cr, d0)
            fell = [bool(np.abs(raw[k] - d0[k]).max() > 0.35) for k in range(4)]
            rec['tiles'].append({'tile': t, 'raw': raw.tolist(), 'used': used.tolist(), 'fallback': fell})
        out['groups'].append(rec)
        R = np.array([r['raw'] for r in rec['tiles']])            # (tiles, 4, 2)
        med = np.median(R, 0)
        fb = np.array([r['fallback'] for r in rec['tiles']])
        print('g%02d d0 %s | tile median %s | tile spread %s | fallbacks per member %s' % (
            gi, np.round(d0[1:], 2).tolist(), np.round(med[1:], 2).tolist(), np.round(R.std(0)[1:], 3).tolist(),
            fb.sum(0)[1:].tolist()), flush=True)
    json.dump(out, open(sys.argv[1], 'w'), indent=0)


if __name__ == '__main__':
    main()
