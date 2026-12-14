"""Lane f3-focus: per-channel detail of an arm against `off`, from two half-stack renders each.

  python halves.py <out json> <off_even.tiff> <off_odd.tiff> <arm_even.tiff> <arm_odd.tiff> [--finish]
                   [--rect x0,y0,x1,y1] [--flat x0,y0,x1,y1] [--plant-red DX]

Inputs are `strehl stack --demosaic --out cam.tiff` masters (full resolution, linear camera RGB) of the
even and the odd planes of one stack (`STREHL_FRAME_PARITY`), so the two halves of an arm carry
independent noise. With --finish, the default colour finish is applied first (`colour-carry.rs`
`smooth_chroma`: red and blue = green + their difference from green blurred at sigma 1 px, edge
clamped); the renders are made with `STREHL_CARRY_RGB=raw`. --plant-red DX moves the arm's red DX px
along x (linear interpolation) before anything is read: the false-colour measure's planted control.

Per 256 px tile (Hann window, tile mean removed), per channel and band (B1 0.06-0.15, B2 0.15-0.30,
B3 0.30-0.50 cycles/px):
  signal = Re sum F_even conj(F_odd)          (the halves' noise is independent: signal only)
  noise  = sum |F_even - F_odd|^2 / 4          (the noise of one full-stack master's channel)
Subject tiles: green's B1 signal in `off` above 20 times its noise. Reported per channel and band: the
median over subject tiles of the arm's signal over off's (as an amplitude, the square root) and of the
arm's noise power over off's; and the false-colour signal amplitude of (R/mean - G/mean) in 0.05-0.25
cycles/px (acceptance 3), arm over off. The flat-ROI control (--flat): the same estimator on a region
with no detail must read signal near zero against its noise (printed as signal / noise).
"""
import json
import sys

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter

T = 256
BANDS = {'B1': (0.06, 0.15), 'B2': (0.15, 0.30), 'B3': (0.30, 0.50), 'FC': (0.05, 0.25)}


def load(path, finish):
    img = tifffile.imread(path)
    if img.ndim == 3 and img.shape[0] in (3, 4) and img.shape[-1] not in (3, 4):
        img = img.transpose(1, 2, 0)
    img = img[..., :3].astype(np.float32)
    if finish:
        for c in (0, 2):
            d = img[..., c] - img[..., 1]
            img[..., c] = img[..., 1] + gaussian_filter(d, 1.0, mode='nearest', truncate=3.0)
    return img


def masks():
    f = np.fft.fftfreq(T)
    r = np.hypot(f[None, :], f[:, None])
    return {b: (r >= lo) & (r < hi) for b, (lo, hi) in BANDS.items()}


HANN = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
M = masks()


def tile_spectra(a, b, rect):
    """Per tile (ty, tx): per channel and band, (signal, noise, mean); plus false colour."""
    x0, y0, x1, y1 = rect
    out = {}
    for ty in range(y0 // T, y1 // T):
        for tx in range(x0 // T, x1 // T):
            sl = np.s_[ty * T:(ty + 1) * T, tx * T:(tx + 1) * T]
            ta, tb = a[sl], b[sl]
            rec = {}
            means = []
            for c in range(3):
                pa, pb = ta[..., c], tb[..., c]
                mean = 0.5 * (pa.mean() + pb.mean())
                means.append(mean)
                fa = np.fft.fft2((pa - pa.mean()) * HANN)
                fb = np.fft.fft2((pb - pb.mean()) * HANN)
                cross = (fa * np.conj(fb)).real
                diff = np.abs(fa - fb) ** 2 / 4
                rec['RGB'[c]] = {bn: (float(cross[m].sum()), float(diff[m].sum())) for bn, m in M.items()}
            if min(means) > 0:
                fc = []
                for t in (ta, tb):
                    v = t[..., 0] / means[0] - t[..., 1] / means[1]
                    fc.append(np.fft.fft2((v - v.mean()) * HANN))
                rec['FC'] = float((fc[0] * np.conj(fc[1])).real[M['FC']].sum())
            rec['mean'] = [float(m) for m in means]
            out[(ty, tx)] = rec
    return out


def main():
    args = sys.argv[1:]
    finish = '--finish' in args
    rect = flat = None
    plant = 0.0
    pos = []
    i = 0
    while i < len(args):
        if args[i] == '--rect':
            rect = tuple(int(v) for v in args[i + 1].split(','))
            i += 2
        elif args[i] == '--flat':
            flat = tuple(int(v) for v in args[i + 1].split(','))
            i += 2
        elif args[i] == '--plant-red':
            plant = float(args[i + 1])
            i += 2
        elif args[i] == '--finish':
            i += 1
        else:
            pos.append(args[i])
            i += 1
    out_json, oe, oo, ae, ao = pos
    imgs = [load(p, finish) for p in (oe, oo, ae, ao)]
    if plant:
        from scipy.ndimage import shift as nd_shift
        for j in (2, 3):
            imgs[j][..., 0] = nd_shift(imgs[j][..., 0], (0.0, plant), order=1, mode='nearest')
    H, W = imgs[0].shape[:2]
    if rect is None:
        rect = (T, T, W - T, H - T)
    off = tile_spectra(imgs[0], imgs[1], rect)
    arm = tile_spectra(imgs[2], imgs[3], rect)
    subject = [k for k, r in off.items() if r['G']['B1'][0] > 20 * r['G']['B1'][1]]
    res = {'subject_tiles': len(subject), 'tiles': len(off), 'finish': finish, 'rect': rect, 'bands': {}}
    for c in 'RGB':
        for bn in ('B1', 'B2', 'B3'):
            sig = [arm[k][c][bn][0] / off[k][c][bn][0] for k in subject
                   if off[k][c][bn][0] > 3 * off[k][c][bn][1] and arm[k][c][bn][0] > 0]
            noi = [arm[k][c][bn][1] / off[k][c][bn][1] for k in subject if off[k][c][bn][1] > 0]
            res['bands'][c + bn] = {
                'tiles': len(sig),
                'amplitude': float(np.sqrt(np.median(sig))) if sig else None,
                'amplitude_q16_84': [float(np.sqrt(np.quantile(sig, q))) for q in (0.16, 0.84)] if sig else None,
                'noise_power': float(np.median(noi)) if noi else None,
                # Acceptance 7: tiles whose signal power fell by more than 2 % against off.
                'power_min': float(np.min(sig)) if sig else None,
                'tiles_below_0_98': int(sum(1 for v in sig if v < 0.98)),
            }
    fc = [arm[k]['FC'] / off[k]['FC'] for k in subject if off[k].get('FC', 0) > 0 and arm[k].get('FC', 0) > 0]
    res['false_colour_amplitude'] = float(np.sqrt(np.median(fc))) if fc else None
    res['false_colour_tiles'] = len(fc)
    if flat:
        fo = tile_spectra(imgs[0], imgs[1], flat)
        fa = tile_spectra(imgs[2], imgs[3], flat)
        ctl = {}
        for name, t in (('off', fo), ('arm', fa)):
            for c in 'RGB':
                for bn in ('B1', 'B2', 'B3'):
                    s = sum(r[c][bn][0] for r in t.values())
                    n = sum(r[c][bn][1] for r in t.values())
                    ctl['%s %s%s' % (name, c, bn)] = s / n if n > 0 else None
        res['flat_signal_over_noise'] = ctl
    json.dump(res, open(out_json, 'w'), indent=1)
    print('subject tiles %d of %d, finish %s' % (len(subject), len(off), finish))
    for k, v in res['bands'].items():
        print('  %s: amplitude %s (16-84 %s), noise power %s, tiles %d, power min %s, tiles under 0.98 %d' % (
            k, None if v['amplitude'] is None else '%.3f' % v['amplitude'],
            v['amplitude_q16_84'] and ['%.3f' % q for q in v['amplitude_q16_84']],
            None if v['noise_power'] is None else '%.3f' % v['noise_power'], v['tiles'],
            None if v['power_min'] is None else '%.3f' % v['power_min'], v['tiles_below_0_98']))
    print('  false colour amplitude %s over %d tiles' % (res['false_colour_amplitude'], res['false_colour_tiles']))
    if flat:
        print('  flat ROI signal/noise:', {k: None if v is None else round(v, 3) for k, v in res['flat_signal_over_noise'].items()})


if __name__ == '__main__':
    main()
