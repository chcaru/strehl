"""Review of qf-step34: per-tile coherent gain of an arm against step 17, after sub-pixel registration.

    python -I tilegain.py <out.npz> <ref master> <arm master | plant:<kind>> [<arm label>]

The lane's power ratio cannot tell lost detail from added noise (noise adds power) and it cannot see a tile
whose detail is replaced by something else of the same power. This reading registers each 128 px tile of the
arm to step 17 (phase correlation, 1/50 px, on cube-root luma, a 32 px margin each side), shifts the arm's tile
by that amount in the Fourier domain and then measures per difference-of-Gaussian band (B0 sigma 0.5/1, B1 1/2,
B2 2/4) over the central 128 px:

  p   = P_arm / P_ref            the lane's power ratio
  g   = <arm, ref> / P_ref       the coherent gain: how much of step 17's band the arm carries in phase
  rho = <arm, ref> / sqrt(P_arm P_ref)

A pure blur h gives g = mean(h) and p = mean(h^2), so g > p and rho near 1. Independent noise in the arm raises
p and lowers rho, leaving g. Noise in the reference lowers g and rho. A residual misregistration lowers g and
rho. Controls (plant kinds, made from the reference): shift (a known 0.37, -0.23 px Fourier shift: registration
must give g = 1 back), blur05 (variance-matched 0.5 px blur), noise (Gaussian noise whose finest-band power in
smooth tones is 0.8 x step 17's own, as step 34's extra noise).
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi
from skimage.registration import phase_cross_correlation

T, M = 128, 32
out, refp, armp = sys.argv[1], sys.argv[2], sys.argv[3]
ref = tifffile.memmap(refp)
H, W = ref.shape[:2]
plant = armp[6:] if armp.startswith('plant:') else None
arm = None if plant else tifffile.memmap(armp)
if arm is not None and arm.shape != ref.shape:
    raise SystemExit('shape %s differs from %s' % (arm.shape, ref.shape))


def cbrt_luma(a):
    a = np.asarray(a, dtype=np.float32)
    return np.cbrt(np.maximum(0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2], 0))


def blur(x, s):
    a = s * s / 2
    k = np.array([a, 1 - 2 * a, a], np.float32)
    return ndi.convolve1d(ndi.convolve1d(x, k, axis=0, mode='reflect'), k, axis=1, mode='reflect')


def fshift(x, dy, dx):
    f = np.fft.fft2(x)
    ky = np.fft.fftfreq(x.shape[0])[:, None]
    kx = np.fft.fftfreq(x.shape[1])[None, :]
    return np.real(np.fft.ifft2(f * np.exp(-2j * np.pi * (ky * dy + kx * dx)))).astype(np.float32)


def bands(x):
    g = [ndi.gaussian_filter(x, s) for s in (0.5, 1.0, 2.0, 4.0)]
    return [g[0] - g[1], g[1] - g[2], g[2] - g[3]]


ty, tx = (H - 2 * M) // T, (W - 2 * M) // T
res = {k: np.full((3, ty, tx), np.nan) for k in ('pref', 'parm', 'cross')}
shift = np.full((2, ty, tx), np.nan)
# the same products per 16 px cell (cell grid of the lane's audit: tile (iy, ix) holds cells 2 + 8 iy .. and
# 2 + 8 ix ..), so that cell classes (glints out, detailed, depth) can be applied afterwards
CH, CW = H // 16, W // 16
cell = {k: np.full((3, CH, CW), np.nan) for k in ('pref', 'parm', 'cross')}
err = np.full((ty, tx), np.nan)
level = np.full((ty, tx), np.nan)
peak = np.full((ty, tx), np.nan)
rng = np.random.default_rng(5)
NOISE_SD = None
SIGC = None
if plant and plant.startswith('band:'):
    # bands.py's banding plant: sigma = a x distance to the nearest step-34 plane (0 .. 1 step-17 plane),
    # distance from d17 (the map the measure uses) or d34 (step 34's own map x 2 where it measured)
    _, a_, truth = plant.split(':')
    a_ = float(a_)
    RUNS = 'C:/strehl-scratch/impl/qf-step34/runs'
    d17 = tifffile.imread(RUNS + '/s17-def/result.depth.tif').astype(np.float64)
    dep = d17[0].copy()
    if truth == 'd34':
        d34 = tifffile.imread(RUNS + '/s34-giv/result.depth.tif').astype(np.float64)
        vv, cc = np.unique(d34[0][d34[1] > 0], return_counts=True)
        use = (d34[1] >= 10) & (d34[0] != vv[np.argmax(cc)])
        dep[use] = 2 * d34[0][use]
    SIGC = a_ * np.clip(np.abs(dep - 2 * np.round(dep / 2)), 0, 1)
    SIGC[(dep < 0.5) | (dep > 62.5)] = 0
    SIGC = np.round(SIGC / a_ * 8) / 8 * a_
if plant == 'noise':
    # finest-band power of step 17 in smooth tones, measured as in the lane (cube root, B0); white noise of sd s
    # has B0 power s^2 * c with c measured here once on a synthetic field
    z = rng.standard_normal((512, 512)).astype(np.float32)
    c = float((bands(z)[0][32:-32, 32:-32] ** 2).mean())
    # step 17's smooth B0 power per pixel, from the review's cell table
    cells = np.load('C:/strehl-scratch/impl/qf-review-step34/cells/s17-giv.npz')
    P0, L, PK = cells['P'][0], cells['L'], cells['PK']
    subj = (L > 4 * np.percentile(L, 10)) & ~ndi.binary_dilation(PK > 0.8, iterations=1)
    sm = subj & (P0 < np.percentile(P0[subj], 30)) & (L > np.percentile(L[subj], 25)) & (L < np.percentile(L[subj], 75))
    per_px = float(P0[sm].mean() / 256)
    NOISE_SD = float(np.sqrt(0.8 * per_px / c))
    print('noise plant: B0 power per px in smooth tones %.3g; sd %.4g in cube-root luma' % (per_px, NOISE_SD))
for iy in range(ty):
    y0 = M + iy * T
    R = cbrt_luma(ref[y0 - M:y0 + T + M])
    Rl = np.asarray(ref[y0:y0 + T], dtype=np.float32)
    lumal = 0.2126 * Rl[..., 0] + 0.7152 * Rl[..., 1] + 0.0722 * Rl[..., 2]
    if plant is None:
        A = cbrt_luma(arm[y0 - M:y0 + T + M])
    for ix in range(tx):
        x0 = M + ix * T
        r = R[:, x0 - M:x0 + T + M]
        if plant is None:
            a = A[:, x0 - M:x0 + T + M]
        elif plant == 'shift':
            a = fshift(r, 0.37, -0.23)
        elif plant == 'blur05':
            a = blur(r, 0.5)
        elif plant.startswith('band:'):
            # cells of this padded tile: rows y0 - M .. y0 + T + M, columns x0 - M .. x0 + T + M (16 px cells)
            sc = SIGC[(y0 - M) // 16:(y0 + T + M) // 16, (x0 - M) // 16:(x0 + T + M) // 16]
            pix = np.repeat(np.repeat(sc, 16, 0), 16, 1)
            a = r.copy()
            for lv in np.unique(pix):
                if lv > 0:
                    a[pix == lv] = blur(r, lv)[pix == lv]
        elif plant == 'noise':
            a = r + NOISE_SD * rng.standard_normal(r.shape).astype(np.float32)
        level[iy, ix] = r[M:-M, M:-M].mean()
        peak[iy, ix] = lumal[:, x0 - M:x0 - M + T].max()
        br = bands(r)
        if float((br[1][M:-M, M:-M] ** 2).sum()) < 1e-6:
            continue
        win = np.outer(np.hanning(T + 2 * M), np.hanning(T + 2 * M)).astype(np.float32)
        try:
            sft, e, _ = phase_cross_correlation(br[1] * win + br[0] * win, bands(a)[1] * win + bands(a)[0] * win,
                                                upsample_factor=50, normalization=None)
        except Exception:
            continue
        # the arms' masters differ by their coverage scale (step 17 0.9872, step 34 0.9890 of the field): up to
        # about 9 px apart at the frame's sides
        if np.abs(sft).max() > 16:
            continue
        a2 = fshift(a, sft[0], sft[1])
        ba = bands(a2)
        cy, cx = 2 + 8 * iy, 2 + 8 * ix
        for i in range(3):
            u, v = br[i][M:-M, M:-M], ba[i][M:-M, M:-M]
            res['pref'][i, iy, ix] = float((u * u).sum())
            res['parm'][i, iy, ix] = float((v * v).sum())
            res['cross'][i, iy, ix] = float((u * v).sum())
            for k, prod in (('pref', u * u), ('parm', v * v), ('cross', u * v)):
                cell[k][i, cy:cy + 8, cx:cx + 8] = prod.reshape(8, 16, 8, 16).sum(axis=(1, 3))
        shift[:, iy, ix] = sft
        err[iy, ix] = e
np.savez(out, **res, cpref=cell['pref'], cparm=cell['parm'], ccross=cell['cross'], shift=shift, err=err, level=level, peak=peak, T=T, M=M, ref=refp, arm=armp)
ok = np.isfinite(res['pref'][1])
print('%s: tiles %d of %d; median shift %.3f, %.3f px; shift p5..p95 y %.2f..%.2f x %.2f..%.2f' % (
    out, ok.sum(), ty * tx, np.nanmedian(shift[0]), np.nanmedian(shift[1]), *np.nanpercentile(shift[0], [5, 95]),
    *np.nanpercentile(shift[1], [5, 95])))
