"""Score estimators of a half-stack picture against the other, independent half: TEST blocks only, and only
where the two halves are the same picture.

  python score2.py <out.json> --x X --y Y --est name=picture [...] [--clean C] [--block N] [--mx MX --my MY]

X: what the estimators were made from, or the "do nothing" baseline; Y: the independent half, processed like
X. Each estimator Z is a function of the X half (and of smooth maps of the pair). Pictures: .tiff masters or
.npy (H, W, 3). --mx/--my: the pair the mismatch mask and the strata come from when it is not X, Y themselves
(the fold-only halves, when X and Y are restored halves).

Why not the audit's tiles (score.py): on a butterfly's iridescent scales the halves differ mostly by glints
that change from plane to plane, a 256 px tile's sums are then glint sums, and an estimator that dims glints
toward their average reads as a denoiser. Here every sum is over pixels:
  * each 1024 px test block of each picture is band-passed in the Fourier domain (the audit's bands B1
    0.06-0.15, B2 0.15-0.30, B3 0.30-0.50 cy/px and its 0.02 cy/px rings, axis bins out) and returned to
    pixels; a 64 px border of every block is left out (wrap-around);
  * `body` pixels are outside the guard (lib.mismatch of the pair grown by the receptive field: where no
    estimator is allowed to act); `mismatch` pixels are the rest, and are NEUTRALISED before the band-pass
    (every picture replaced there by the half-mean, feathered) so that a glint's ringing cannot reach the
    scored pixels; ground = local level (65 px box of the half-mean luminance) under 2 % of the 90th
    percentile; dark / mid / bright = thirds of the body pixels by local level;
  * every product is divided by the local level squared (contrast units).
Per stratum and band:
  S = sum Xb Yb (shared signal), N = sum (Xb - Yb)^2 / 2 (one half's noise), snr = S / N
  kept = sum Zb Yb / S                  signal amplitude kept
  risk = (sum (Zb - Yb)^2 - N) / N      unbiased estimate of MSE(Z, clean) / MSE(X, clean); Y's noise is
                                        independent of Z. 1 = the input; lower is better; it charges lost
                                        signal and invented structure alike. Fooled when the halves differ by
                                        picture (hence the body mask), and by fixed-pattern noise that both
                                        halves share (counted as signal: keeping it is rewarded).
  rho  = (sum Zb^2 - kept^2 S) / kept^2 / N   noise left at matched signal amplitude (a linear filter: ~1)
  moved = sum (Zb - Xb)^2 / (2 N)       how far the estimator moved the picture, in units of the noise
Linear oracles from the same sums (what the best LINEAR filter could reach with perfect knowledge of the
spectra): wiener = sum_rings S N / (S + N) / sum N with one filter per stratum; wiener_block = one filter per
stratum and test block. colour: mean of Z over mean of X per channel on the stratum's pixels (R, G, B).
"""
import argparse
import pathlib

import numpy as np
import torch

import lib

BORDER = 64


def filters(n, dev):
    f = torch.fft.fftfreq(n, device=dev, dtype=torch.float64)
    fy, fx = f[:, None], f[None, :]
    fr = torch.hypot(fy, fx)
    axis = (fy.abs() < 1.5 / 256) | (fx.abs() < 1.5 / 256)
    m = []
    for lo, hi in lib.BANDS:
        m.append((fr >= lo) & (fr < hi) & ~axis)
    for lo, hi in zip(lib.RING_EDGES[:-1], lib.RING_EDGES[1:]):
        m.append((fr >= float(lo)) & (fr < float(hi)) & ~axis)
    return torch.stack(m)


CHAN = 'luma'


def lum_t(t):
    """The scored plane: luminance, one channel, or a chroma difference (R - G, B - G)."""
    if CHAN == 'luma':
        return (t * torch.tensor(lib.LUMA, device=t.device)[:, None, None]).sum(0)
    if CHAN in 'rgb':
        return t['rgb'.index(CHAN)]
    if CHAN == 'rg':
        return t[0] - t[1]
    if CHAN == 'bg':
        return t[2] - t[1]
    raise SystemExit('--chan luma|r|g|b|rg|bg')


def lum_level(t):
    return (t * torch.tensor(lib.LUMA, device=t.device)[:, None, None]).sum(0)


def read_block(pic, y0, x0, n):
    if isinstance(pic, torch.Tensor):
        return pic[:, y0:y0 + n, x0:x0 + n]
    return lib.to_t(np.asarray(pic[y0:y0 + n, x0:x0 + n, :3], dtype=np.float32))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--x', required=True)
    ap.add_argument('--y', required=True)
    ap.add_argument('--est', nargs='*', default=[])
    ap.add_argument('--clean')
    ap.add_argument('--mx')
    ap.add_argument('--my')
    ap.add_argument('--chan', default='luma', help='luma | r | g | b | rg | bg (chroma differences)')
    ap.add_argument('--block', type=int)
    ap.add_argument('--no-neutralise', action='store_true', help='control: leave the guarded pixels in before the band-pass')
    ap.add_argument('--train', action='store_true', help='read the TRAIN blocks instead (for fitting, never for a score)')
    a = ap.parse_args()
    if a.block:
        lib.BLOCK = a.block
    global CHAN
    CHAN = a.chan
    n = lib.BLOCK
    dev = lib.DEV

    def opened(p):
        return np.load(p, mmap_mode='r') if str(p).endswith('.npy') else lib.to_t(lib.load(p))
    with torch.no_grad():
        X, Y = opened(a.x), opened(a.y)
        if not isinstance(X, torch.Tensor):
            X = lib.to_t(np.asarray(X, dtype=np.float32))
        if not isinstance(Y, torch.Tensor):
            Y = lib.to_t(np.asarray(Y, dtype=np.float32))
        if a.mx:
            MX, MY = lib.to_t(lib.load(a.mx)), lib.to_t(lib.load(a.my))
        else:
            MX, MY = X, Y
        d = lib.highpass_diff(MX, MY)
        s = lib.noise_map(MX, MY, d=d)
        g = lib.mismatch(MX, MY, s, d=d, grow=lib.GUARD)      # the guard: where no estimator may act
        del d, s
        far = g < 0.02                                         # scored pixels: wholly outside the guard
        keep = (1 - g)[None]
        if a.no_neutralise:
            keep = torch.ones_like(keep)                       # control: shows what the ringing does
        L = lib.box(lum_level(0.5 * (MX + MY))[None], 65)[0]
        del MX, MY
        ests = {}
        for e in a.est:
            k, v = e.split('=', 1)
            ests[k] = np.load(v, mmap_mode='r') if v.endswith('.npy') else lib.load(v)
        clean = np.load(a.clean, mmap_mode='r') if a.clean else None
        tr_, te = lib.blocks(X.shape[1:])
        if a.train:
            te = tr_
        inner = torch.zeros(n, n, dtype=torch.bool, device=dev)
        inner[BORDER:n - BORDER, BORDER:n - BORDER] = True
        # strata thresholds from all test blocks
        Ls = torch.cat([L[y0:y0 + n, x0:x0 + n][inner] for y0, x0 in te])
        fs = torch.cat([far[y0:y0 + n, x0:x0 + n][inner] for y0, x0 in te])
        ref = torch.quantile(Ls[::17].double(), 0.9).item()
        gthr = 0.02 * ref
        sub = Ls[(Ls >= gthr) & fs]
        q1, q2 = (torch.quantile(sub[::17].double(), q).item() for q in (1 / 3, 2 / 3))
        names = ['ground', 'dark', 'mid', 'bright', 'body', 'mismatch']
        share = {}
        tot = float(len(Ls))
        filt = filters(n, dev)
        nf = filt.shape[0]
        keys = ['S', 'D', 'PX'] + [k + ':' + e for e in ests for k in ('C', 'E', 'P', 'M', 'Ec')] + ['Xc']
        acc = {s_: {k: np.zeros((len(te), nf)) for k in keys} for s_ in names}
        col = {s_: {e: np.zeros((2, 3)) for e in ests} for s_ in names}
        lev = {s_: [0.0, 0.0] for s_ in names}
        for bi, (y0, x0) in enumerate(te):
            Lb = L[y0:y0 + n, x0:x0 + n]
            fb = far[y0:y0 + n, x0:x0 + n]
            w = 1.0 / Lb.clamp_min(gthr).double() ** 2
            masks = {'ground': inner & (Lb < gthr) & fb,
                     'dark': inner & (Lb >= gthr) & (Lb < q1) & fb,
                     'mid': inner & (Lb >= q1) & (Lb < q2) & fb,
                     'bright': inner & (Lb >= q2) & fb,
                     'body': inner & (Lb >= gthr) & fb,
                     'mismatch': inner & (Lb >= gthr) & ~fb}
            # Neutralise the guarded pixels BEFORE the band-pass: there every picture is replaced by the
            # half-mean (feathered), so the differences X - Y and Z - Y vanish. A brick-wall band filter
            # rings, and a glint's half-difference is thousands of noise sd: left in, its ringing is most
            # of the "noise" of dark pixels 20 px away (it was 99 % of it on the scarab's ground).
            kb = keep[:, y0:y0 + n, x0:x0 + n]
            xr, yr = X[:, y0:y0 + n, x0:x0 + n], Y[:, y0:y0 + n, x0:x0 + n]
            mb = 0.5 * (xr + yr)
            xb3, yb3 = mb + kb * (xr - mb), mb + kb * (yr - mb)
            FX = torch.fft.fft2(lum_t(xb3).double())
            FY = torch.fft.fft2(lum_t(yb3).double())
            FZ, z3 = {}, {}
            for e in ests:
                z3[e] = mb + kb * (read_block(ests[e], y0, x0, n) - mb)
                FZ[e] = torch.fft.fft2(lum_t(z3[e]).double())
            FC = torch.fft.fft2(lum_t(mb + kb * (read_block(clean, y0, x0, n) - mb)).double()) if clean is not None else None
            for s_ in names:
                m = masks[s_]
                lev[s_][0] += float(Lb[m].sum())
                lev[s_][1] += float(m.sum())
                for e in ests:
                    col[s_][e][0] += z3[e][:, m].double().sum(1).cpu().numpy()
                    col[s_][e][1] += xb3[:, m].double().sum(1).cpu().numpy()
            wm = {s_: (w * masks[s_]) for s_ in names}
            for fi in range(nf):
                fm = filt[fi]
                xb = torch.fft.ifft2(FX * fm).real
                yb = torch.fft.ifft2(FY * fm).real
                cb = torch.fft.ifft2(FC * fm).real if FC is not None else None
                zb = {e: torch.fft.ifft2(FZ[e] * fm).real for e in ests}
                for s_ in names:
                    ww = wm[s_]
                    A = acc[s_]
                    A['S'][bi, fi] = float((ww * xb * yb).sum())
                    A['D'][bi, fi] = float((ww * (xb - yb) ** 2).sum())
                    A['PX'][bi, fi] = float((ww * xb * xb).sum())
                    if cb is not None:
                        A['Xc'][bi, fi] = float((ww * (xb - cb) ** 2).sum())
                    for e in ests:
                        A['C:' + e][bi, fi] = float((ww * zb[e] * yb).sum())
                        A['E:' + e][bi, fi] = float((ww * (zb[e] - yb) ** 2).sum())
                        A['P:' + e][bi, fi] = float((ww * zb[e] ** 2).sum())
                        A['M:' + e][bi, fi] = float((ww * (zb[e] - xb) ** 2).sum())
                        if cb is not None:
                            A['Ec:' + e][bi, fi] = float((ww * (zb[e] - cb) ** 2).sum())
        ring_band = np.array([next((b for b, (lo, hi) in enumerate(lib.BANDS) if lo <= 0.5 * (u + v) < hi), -1)
                              for u, v in zip(lib.RING_EDGES[:-1], lib.RING_EDGES[1:])])
        res = {'strata': {}, 'ground_threshold': gthr, 'tercile_levels': [q1, q2], 'blocks': len(te),
               'x': a.x, 'y': a.y, 'est': a.est}
        for s_ in names:
            A = acc[s_]
            px = lev[s_][1]
            if px < 1000:
                continue
            S, N = A['S'].sum(0), 0.5 * A['D'].sum(0)
            Sb, Nb = np.maximum(A['S'][:, 3:], 0), 0.5 * A['D'][:, 3:]
            Sr, Nr = np.maximum(S[3:], 0), N[3:]
            wg = Sr * Nr / np.maximum(Sr + Nr, 1e-300)
            wb = (Sb * Nb / np.maximum(Sb + Nb, 1e-300)).sum(0)
            o = {'pixels_share': px / tot, 'level': lev[s_][0] / px,
                 'S': S[:3], 'N': N[:3], 'snr': S[:3] / np.maximum(N[:3], 1e-300),
                 'noise_rms_contrast': np.sqrt(N[:3] / px),
                 'ring_snr': S[3:] / np.maximum(N[3:], 1e-300),
                 'wiener': [float(wg[ring_band == b].sum() / Nr[ring_band == b].sum()) for b in range(3)],
                 'wiener_block': [float(wb[ring_band == b].sum() / Nr[ring_band == b].sum()) for b in range(3)],
                 'est': {}}
            print('%-8s %4.1f %% of test pixels, level %.4g | noise rms contrast B1/B2/B3 %.2f / %.2f / %.2f %% | SNR %.3g / %.3g / %.3g | linear oracle risk %.3f / %.3f / %.3f, per block %.3f / %.3f / %.3f'
                  % (s_, 100 * px / tot, o['level'], *(100 * o['noise_rms_contrast']), *o['snr'], *o['wiener'], *o['wiener_block']))
            for e in ests:
                C, E, P, M = (A[k + ':' + e].sum(0) for k in ('C', 'E', 'P', 'M'))
                kept = C / np.where(S != 0, S, np.nan)
                risk = (E - N) / np.maximum(N, 1e-300)
                rho = (P - kept ** 2 * S) / np.maximum(kept ** 2, 1e-12) / np.maximum(N, 1e-300)
                moved = M / np.maximum(2 * N, 1e-300)
                cr = col[s_][e][0] / np.where(col[s_][e][1] != 0, col[s_][e][1], np.nan)
                r = {'kept': kept[:3], 'risk': risk[:3], 'rho': rho[:3], 'moved': moved[:3], 'colour': cr,
                     'ring_kept': kept[3:], 'ring_risk': risk[3:]}
                extra = ''
                if clean is not None:
                    tr = A['Ec:' + e].sum(0) / np.maximum(A['Xc'].sum(0), 1e-300)
                    r['true_risk'] = tr[:3]
                    extra = ' | TRUE risk %.3f / %.3f / %.3f' % tuple(tr[:3])
                o['est'][e] = r
                print('   %-12s kept %.3f / %.3f / %.3f | risk %.3f / %.3f / %.3f | rho %.3f / %.3f / %.3f | moved %.3f / %.3f / %.3f | colour %.4f %.4f %.4f%s'
                      % (e, *kept[:3], *risk[:3], *rho[:3], *moved[:3], *cr, extra))
            res['strata'][s_] = o
        lib.dump(a.out, res)


if __name__ == '__main__':
    main()
