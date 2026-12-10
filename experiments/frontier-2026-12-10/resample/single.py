"""Resample lane E1: one real four-shot plane moved by known sub-pixel shifts with each kernel, against
the exact (Fourier) shift of the same samples.

  python single.py <group.npz> <y0> <x0> [size=768] [out.json]

The two assembled greens a and b of the group carry independent noise. For a kernel K and a phase p:
  T  = Re<K_p a, E_p b> / Re<E_p a, E_p b>     the SIGNAL's amplitude kept (E_p = exact shift)
  P  = <K_p a, K_p a> / <E_p a, E_p a>          power kept (signal + noise): the noise's transfer where
                                                noise dominates
per band (bands.py's B1-B3, Hann window, inner region). Prediction: the kernel's Re H_p(f) weighted by
this tile's own cross-spectrum Re<a, b>(f).
Controls: phase 0 must read T = P = 1 exactly for the interpolating schemes; a planted shift of
(0.30, -0.20) px must be read back from K_p a against a by phase correlation.
"""
import json
import pathlib
import sys

import numpy as np
from skimage.registration import phase_cross_correlation

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kern  # noqa: E402

BANDS = kern.BANDS


def spectra(n):
    f1 = np.fft.fftfreq(n)
    fy, fx = f1[:, None], f1[None, :]
    fr = np.hypot(fy, fx)
    axis = (np.abs(fy) < 1.5 / n) | (np.abs(fx) < 1.5 / n)
    hann = np.outer(np.hanning(n), np.hanning(n))
    return f1, {b: (fr >= lo) & (fr < hi) & ~axis for b, (lo, hi) in BANDS.items()}, hann


def main():
    path, y0, x0 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    size = int(sys.argv[4]) if len(sys.argv) > 4 else 768
    z = np.load(path)
    m = 64
    a = z['ga'][y0:y0 + size, x0:x0 + size].astype(np.float64)
    b = z['gb'][y0:y0 + size, x0:x0 + size].astype(np.float64)
    n = size - 2 * m
    f1, masks, hann = spectra(n)

    def F(img):
        c = img[m:-m, m:-m]
        return np.fft.fft2((c - c.mean()) * hann)

    yy = np.arange(size, dtype=float)
    out = {'group': path, 'origin': [y0, x0], 'size': size, 'level_dn': float(a.mean()), 'kernels': {}}
    phases = [0.0, 0.125, 0.25, 0.375, 0.5]
    names = ['catmull-rom', 'keys-1.0', 'lanczos3', 'bspline3', 'omoms3', 'bspline5', 'bspline7']
    Sab = (F(a) * np.conj(F(b))).real                  # the tile's signal spectrum (noise-free in expectation)
    snr = {bn: float(Sab[mk].sum() / max(1e-9, (0.5 * (np.abs(F(a)) ** 2 + np.abs(F(b)) ** 2) - Sab)[mk].sum())) for bn, mk in masks.items()}
    out['snr_one_green'] = snr
    for name in names:
        qa = kern.prefilter(a, name)
        rows = {}
        for py in phases:
            for px in phases:
                Ea, Eb = kern.shift_fft(a, py, px), kern.shift_fft(b, py, px)
                Ka = kern.gather(a, yy + py, yy + px, name, qa)
                FE, FB, FK = F(Ea), F(Eb), F(Ka)
                Hy = kern.response(name, [py], f1)[0]
                Hx = kern.response(name, [px], f1)[0]
                H2 = np.outer(Hy, Hx)
                row = {}
                for bn, mk in masks.items():
                    den = (FE * np.conj(FB)).real[mk].sum()
                    T = (FK * np.conj(FB)).real[mk].sum() / den
                    P = (np.abs(FK) ** 2)[mk].sum() / (np.abs(FE) ** 2)[mk].sum()
                    Tp = (Sab * H2.real)[mk].sum() / Sab[mk].sum()
                    row[bn] = [float(T), float(P), float(Tp)]
                rows['%.3f,%.3f' % (py, px)] = row
        # planted shift read back (control)
        Kp = kern.gather(a, yy + 0.30, yy - 0.20, name, qa)
        ca, ck = a[m:-m, m:-m], Kp[m:-m, m:-m]
        sh, _, _ = phase_cross_correlation((ca - ca.mean()) * hann, (ck - ck.mean()) * hann, upsample_factor=100, normalization=None)
        out['kernels'][name] = {'by_phase': rows, 'plant_readback': [float(sh[0]), float(sh[1])]}
    if len(sys.argv) > 5:
        json.dump(out, open(sys.argv[5], 'w'), indent=1)
    print('level %.0f DN; one green SNR (signal/noise power) B1 %.1f B2 %.2f B3 %.3f' % (out['level_dn'], snr['B1'], snr['B2'], snr['B3']))
    print('%-12s  plant(0.30,-0.20)   B2 T at (0,0) (.5,0) (.5,.5) | B3 T at (0,.5) (.5,0) (.5,.5) [pred (.5,.5)] | B3 P at (.5,.5) | B3 T rms over phases, min' % 'kernel')
    for name in names:
        r = out['kernels'][name]['by_phase']
        t3 = np.array([r[k]['B3'][0] for k in r])
        print('%-12s  (%+.3f, %+.3f)   %.3f %.3f %.3f | %.3f %.3f %.3f [%.3f] | %.3f | %.3f %.3f' % (
            name, *out['kernels'][name]['plant_readback'], r['0.000,0.000']['B2'][0], r['0.500,0.000']['B2'][0], r['0.500,0.500']['B2'][0],
            r['0.000,0.500']['B3'][0], r['0.500,0.000']['B3'][0], r['0.500,0.500']['B3'][0], r['0.500,0.500']['B3'][2],
            r['0.500,0.500']['B3'][1], float(np.sqrt((t3 ** 2).mean())), float(t3.min())))


if __name__ == '__main__':
    main()
