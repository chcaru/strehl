"""Review qf-cutoff, the estimator's control: planted scenes with a known diffraction cutoff.

    python -I planted.py <out.json> [level_dn] [texture_fraction] [tiles] [extra_blur_sigma_px]

A random texture of power f^-alpha is passed through MTF_diff(|f|/fc) sinc(fx) sinc(fy), sampled twice with
independent noise of the A7CR's model (variance 0.404 x level + 1.334^2, RAW DN) and a sub-pixel translation
between the two, masked to the green quincunx and handed to the same estimator as the RAWs (`bandlib`). It must
return each planted fc, and must tell 0.428 from 0.460. With an extra Gaussian blur (blur the model omits:
misregistration, interpolation, defocus) it shows which way the fit and green's own test then go.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bandlib as bl  # noqa: E402

out = sys.argv[1]
level = float(sys.argv[2]) if len(sys.argv) > 2 else 110.0
frac = float(sys.argv[3]) if len(sys.argv) > 3 else 0.3
ntiles = int(sys.argv[4]) if len(sys.argv) > 4 else 40
extra = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
rng = np.random.default_rng(20261218)
N = 512
f = np.fft.fftfreq(N)
fx, fy = np.meshgrid(f, f)
r = np.hypot(fx, fy)
mask = np.zeros((bl.TILE, bl.TILE), dtype=bool)
mask[0::2, 0::2] = True
mask[1::2, 1::2] = True
results = {}
for fc in (0.400, 0.428, 0.460, 0.500):
    for alpha in (2.0, 3.0):
        otf = bl.mtf_diffraction(r / fc) * np.sinc(fx) * np.sinc(fy) * np.exp(-2 * np.pi ** 2 * extra ** 2 * r ** 2)
        amp = np.where(r > 0, r ** (-alpha / 2), 0.0)
        acc = np.zeros((3, bl.BINS))
        for t in range(ntiles):
            z = (rng.standard_normal((N, N)) + 1j * rng.standard_normal((N, N))) * amp * otf
            d = rng.uniform(-2, 2, size=2)
            a = np.real(np.fft.ifft2(z))
            b = np.real(np.fft.ifft2(z * np.exp(-2j * np.pi * (fx * d[1] + fy * d[0]))))
            s = frac * level / a.std()
            a = level + s * a
            b = level + s * b
            a += rng.standard_normal(a.shape) * np.sqrt(0.404 * np.maximum(a, 0) + 1.334 ** 2)
            b += rng.standard_normal(b.shape) * np.sqrt(0.404 * np.maximum(b, 0) + 1.334 ** 2)
            y0 = x0 = 128
            ta = a[y0:y0 + bl.TILE, x0:x0 + bl.TILE]
            tb = b[y0:y0 + bl.TILE, x0:x0 + bl.TILE]
            cr, a1, a2, _ = bl.pair_terms(bl.tile_spectrum(ta, mask), bl.tile_spectrum(tb, mask))
            acc += np.stack([cr, a1, a2])
        acc /= ntiles
        cross = acc[0]
        noise = 0.5 * (acc[1] + acc[2]) - cross
        fit = bl.fit_cutoff(cross, floor=0.30)
        cube = bl.cube_root_cutoff(cross, fit[0])
        key = 'fc%.3f_alpha%.1f' % (fc, alpha)
        snr = cross / np.maximum(noise, 1e-30)
        results[key] = {'planted': fc, 'alpha': alpha, 'fit_fc': fit[0], 'fit_alpha': fit[1], 'fit_res': fit[2],
                        'cube_root': cube,
                        'snr_by_bin': {('%.3f' % c): round(float(v), 4) for c, v in zip(bl.CENTRES, snr)
                                       if 0.30 < c < 0.50}}
        print(key, 'fit', round(fit[0], 3), 'alpha', round(fit[1], 2), 'cube-root',
              None if cube is None else round(cube, 3), 'snr@0.395', round(float(snr[39]), 3),
              'snr@0.425', round(float(snr[42]), 3), 'snr@0.455', round(float(snr[45]), 3), flush=True)
json.dump({'extra_blur_sigma_px': extra, 'level': level, 'texture_fraction': frac, 'tiles': ntiles, 'results': results}, open(out, 'w'),
          indent=1)
