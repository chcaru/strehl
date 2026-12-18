"""qf-aperture, step 1: tile spectra of every RAW of rig day 12's aperture series (read only).

    python -I scan.py units            white-noise transfer of the pipeline, per band (unit variance per site)
    python -I scan.py pairs [f ...]    for each aperture and lens position: both rounds' frames, per tile
    python -I scan.py check            list what is cached

RAW route (AGENTS.md): each .straw is restored by this worktree's own release build of strehl-raw-archive
(its `restore` verifies every original byte) into scratch, read with rawpy (raw_image_visible copied INSIDE
the context), cut to the active area (crop margins 20 / 32, even, so the pattern stays RGGB), black 512 per
site removed, and the restored file deleted at once. Nothing is written under the capture folder.

Per frame, on one fixed tile grid (64 x 64 sensor px, 99 rows x 148 columns, no overlap):
- green: the quincunx, the red and blue sites filled by the mean of their four green neighbours (one fixed
  linear filter for every frame); 64 px Hann tiles; Hann-weighted mean m, Hann^2-weighted mean m2 (the noise
  term's level), and band power P_b = sum over the band's bins of |FFT(w (x - m))|^2 / sum w^2. Bands in
  cycles per sensor px, radial, kept inside the green quincunx's alias-free diamond |fx| + |fy| < 0.5, the
  two axis lines (fx = 0 or fy = 0) left out (row and column pattern noise lives there).
- red and blue: their own pitch-2 lattices, 32 x 32 Hann tiles over the same footprint, bands 0.05 to 0.25
  cycles per sensor px (to the lattice's Nyquist), axis lines left out. Aliased past 0.25: indicative only.
- the largest raw value in the tile's footprint (any site), for the clip rule.

Per position, round 1 against round 2 at the same aperture (the cross-spectrum, no noise bias):
- a global integer shift by phase correlation of the central 2048 px of green;
- per tile, the sub-pixel shift from the phase of the cross-spectrum in 0.02 to 0.09 cycles/px only (a band
  disjoint from every measured band, so its noise does not enter the measured cross power);
- a smooth field (quadratic in x and y, weighted, two passes with 3-sigma clipping) through the per-tile shifts;
- C_b = Re sum_b F1 conj(F2) exp(-2 pi i f.d) / sum w^2, with d from the field (C_G) and from the tile's own
  low-band estimate (C_Gt). Expected value: the product of the two rounds' transfers of the scene in that band.
  Fooled DOWN by misregistration left after the field (cos(2 pi f d)) and by focus that moved between the
  rounds; fooled UP by nothing that is independent between the frames. Pixel-tied pattern is common to both.
"""
import json
import pathlib
import subprocess
import sys
import time

import numpy as np
import rawpy
import scipy.fft as sfft

CAP = pathlib.Path('C:/strehl-scratch/impl/rig/caps/day12/aperture')
ARCH = pathlib.Path('C:/strehl-scratch/impl/wt/qf-aperture/target/release/strehl-raw-archive.exe')
SCR = pathlib.Path('C:/strehl-scratch/impl/qf-aperture')
TMP = SCR / 'tmp-raw'
OUT = SCR / 'scan'
HERE = pathlib.Path(__file__).resolve().parent

T = 64                      # green tile, sensor px
TL = 32                     # red / blue tile, lattice samples
H, W = 6336, 9504
NY, NX = H // T, W // T     # 99 x 148
PAD = 24
BLACK = 512.0
G_EDGES = [0.02, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]
C_EDGES = [0.05, 0.10, 0.15, 0.20, 0.25]       # sensor cycles/px for red and blue
REG_BAND = (0.02, 0.09)


def hann(n):
    w = 0.5 - 0.5 * np.cos(2 * np.pi * (np.arange(n) + 0.5) / n)
    return np.outer(w, w).astype(np.float32)


WG = hann(T)
WC = hann(TL)


def band_matrix(n, edges, scale):
    """One-hot (n*n, nbands) for radial bands of `edges` (sensor cycles/px); `scale` = sensor px per sample."""
    f = sfft.fftfreq(n) / scale
    fy, fx = np.meshgrid(f, f, indexing='ij')
    fr = np.hypot(fy, fx)
    axis = (np.abs(fy) < 1e-12) | (np.abs(fx) < 1e-12)
    inside = (np.abs(fx) + np.abs(fy) < 0.5 - 1e-9) if scale == 1 else np.ones_like(fr, bool)
    M = np.zeros((n * n, len(edges) - 1), np.float32)
    for b in range(len(edges) - 1):
        sel = (fr >= edges[b]) & (fr < edges[b + 1]) & ~axis & inside
        M[sel.ravel(), b] = 1
    return M, fy, fx


MG, FYG, FXG = band_matrix(T, G_EDGES, 1)
MC, FYC, FXC = band_matrix(TL, C_EDGES, 2)
_fr = np.hypot(FYG, FXG)
REG = ((_fr >= REG_BAND[0]) & (_fr < REG_BAND[1])).ravel()


def manifest():
    return json.loads((CAP / 'manifest.json').read_text())


def decode(rel):
    TMP.mkdir(parents=True, exist_ok=True)
    src = CAP / rel
    name = src.name[:-len('.straw')]
    path = TMP / name
    if path.exists():
        path.unlink()
    r = subprocess.run([str(ARCH), 'restore', str(src), '--output-dir', str(TMP)], capture_output=True, text=True)
    assert r.returncode == 0, (r.returncode, r.stderr)
    try:
        with rawpy.imread(str(path)) as raw:
            img = raw.raw_image_visible.copy()
            s = raw.sizes
            pat = raw.raw_pattern.copy()
            desc = raw.color_desc.decode()
            blk = list(raw.black_level_per_channel)
    finally:
        path.unlink()
    assert (s.crop_top_margin, s.crop_left_margin, s.crop_height, s.crop_width) == (20, 32, H, W), s
    assert [desc[pat[y, x]] for y in (0, 1) for x in (0, 1)] == ['R', 'G', 'G', 'B'], (pat, desc)
    assert blk == [512, 512, 512, 512], blk
    a = img[20:20 + H, 32:32 + W]
    return a


def green_fill(a):
    """Float32 green: the quincunx as measured, red and blue sites the mean of their four green neighbours."""
    g = a.astype(np.float32) - BLACK
    p = np.pad(g, 1, mode='reflect')
    nb = 0.25 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:])
    out = g.copy()
    out[0::2, 0::2] = nb[0::2, 0::2]
    out[1::2, 1::2] = nb[1::2, 1::2]
    return out


def tiles(img, n, ny, nx):
    return img[:ny * n, :nx * n].reshape(ny, n, nx, n).transpose(0, 2, 1, 3).reshape(ny * nx, n, n)


def spectra(t, w):
    """Tile stack -> (m, m2, F) with F the FFT of w (x - m)."""
    sw, sw2 = w.sum(), (w * w).sum()
    m = (t * w).sum((1, 2)) / sw
    m2 = (t * w * w).sum((1, 2)) / sw2
    F = sfft.fft2((t - m[:, None, None]) * w, workers=8)
    return m, m2, F


def bandpow(F, M, w):
    n = F.shape[0]
    return ((F.real ** 2 + F.imag ** 2).reshape(n, -1) @ M) / (w * w).sum()


def frame_stats(a):
    g = green_fill(a)
    st = {}
    m, m2, F = spectra(tiles(g, T, NY, NX), WG)
    st['mG'], st['m2G'], st['PG'] = m, m2, bandpow(F, MG, WG)
    for ch, (oy, ox) in (('R', (0, 0)), ('B', (1, 1))):
        c = a[oy::2, ox::2].astype(np.float32) - BLACK
        m, m2, Fc = spectra(tiles(c, TL, NY, NX), WC)
        st['m' + ch], st['m2' + ch], st['P' + ch] = m, m2, bandpow(Fc, MC, WC)
    st['max'] = tiles(a, T, NY, NX).max((1, 2)).astype(np.float32)
    return st, g, F


def global_shift(g1, g2):
    cy, cx = H // 2, W // 2
    s = 1024
    A = g1[cy - s:cy + s, cx - s:cx + s]
    B = g2[cy - s:cy + s, cx - s:cx + s]
    w = hann(2 * s)
    FA = sfft.fft2((A - A.mean()) * w, workers=8)
    FB = sfft.fft2((B - B.mean()) * w, workers=8)
    X = FB * np.conj(FA)
    # Whitened, then low-passed (scale 0.04 cycles/px): pixel-tied pattern and clipped glints, which sit at
    # zero shift or anywhere, live at high frequencies; the scene's drift is read from the low band.
    f = sfft.fftfreq(2 * s)
    lp = np.exp(-(f[:, None] ** 2 + f[None, :] ** 2) / 0.04 ** 2)
    r = sfft.ifft2(X / (np.abs(X) + 1e-9) * lp, workers=8).real
    iy, ix = np.unravel_index(np.argmax(r), r.shape)
    dy = iy if iy < s else iy - 2 * s
    dx = ix if ix < s else ix - 2 * s
    return int(dy), int(dx)


def tile_shift(X):
    """Per tile (dy, dx) in px from the cross-spectrum's phase in the registration band, and its weight."""
    Xr = X.reshape(X.shape[0], -1)[:, REG]
    fy, fx = FYG.ravel()[REG], FXG.ravel()[REG]
    wgt = np.abs(Xr)
    ph = np.angle(Xr)
    a11 = (wgt * fy * fy).sum(1)
    a12 = (wgt * fy * fx).sum(1)
    a22 = (wgt * fx * fx).sum(1)
    b1 = (wgt * fy * ph).sum(1)
    b2 = (wgt * fx * ph).sum(1)
    det = a11 * a22 - a12 * a12
    det = np.where(det == 0, np.inf, det)
    dy = (a22 * b1 - a12 * b2) / det / (2 * np.pi)
    dx = (a11 * b2 - a12 * b1) / det / (2 * np.pi)
    return dy, dx, wgt.sum(1)


def field_fit(yc, xc, d, wgt, ok):
    Y, X = (yc - H / 2) / (H / 2), (xc - W / 2) / (W / 2)
    A = np.stack([np.ones_like(Y), Y, X, Y * Y, X * X, X * Y], 1)
    use = ok.copy()
    for _ in range(3):
        sw = np.sqrt(wgt[use])
        coef = np.linalg.lstsq(A[use] * sw[:, None], d[use] * sw, rcond=None)[0]
        res = d - A @ coef
        sd = np.sqrt(np.average(res[use] ** 2, weights=wgt[use]))
        use = ok & (np.abs(res) < 3 * sd)
    return A @ coef, coef, float(sd), int(use.sum())


def cross_pair(g1, g2, F1, shift):
    """The cross-spectrum after a whole-pixel shift; the shift is moved by the per-tile estimates' weighted
    median until that median is under half a pixel (at most three passes)."""
    for _ in range(3):
        out, meta = cross_once(g1, g2, F1, shift)
        ok = out['valid'] & (out['wreg'] > np.percentile(out['wreg'][out['valid']], 75))
        my, mx = np.median(out['dyt'][ok]), np.median(out['dxt'][ok])
        if abs(my) < 0.5 and abs(mx) < 0.5:
            break
        shift = (shift[0] + int(round(my)), shift[1] + int(round(mx)))
    meta['passes_median'] = [float(my), float(mx)]
    return out, meta


def cross_once(g1, g2, F1, shift):
    Dy, Dx = shift
    gp = np.pad(g2, PAD, mode='reflect')
    ys = np.arange(NY) * T
    xs = np.arange(NX) * T
    yy, xx = np.meshgrid(ys, xs, indexing='ij')
    yy, xx = yy.ravel(), xx.ravel()
    oy, ox = PAD + Dy, PAD + Dx
    valid = (yy + Dy >= 0) & (xx + Dx >= 0) & (yy + Dy + T <= H) & (xx + Dx + T <= W)
    t2 = tiles(gp[oy:oy + NY * T, ox:ox + NX * T], T, NY, NX)
    _, _, F2 = spectra(t2, WG)
    X = F1 * np.conj(F2)
    del F2
    dyt, dxt, wgt = tile_shift(X)
    yc, xc = yy + T / 2, xx + T / 2
    ok = valid & (wgt > np.percentile(wgt[valid], 50)) & (np.abs(dyt) < 4) & (np.abs(dxt) < 4)
    fy, cy, sdy, ny = field_fit(yc, xc, dyt, wgt, ok)
    fx, cx, sdx, nx = field_fit(yc, xc, dxt, wgt, ok)
    sw2 = (WG * WG).sum()
    out = {}
    for name, (ddy, ddx) in (('CG', (fy, fx)), ('CGt', (dyt, dxt))):
        ramp = np.exp(-2j * np.pi * (FYG[None] * ddy[:, None, None] + FXG[None] * ddx[:, None, None]))
        out[name] = ((X * ramp).real.reshape(X.shape[0], -1) @ MG) / sw2
        del ramp
    out.update(dyt=dyt, dxt=dxt, fy=fy, fx=fx, wreg=wgt, valid=valid)
    meta = dict(shift=[Dy, Dx], field_y=cy.tolist(), field_x=cx.tolist(), resid_sd=[sdy, sdx], used=[ny, nx])
    return out, meta


def cross_colour(a1, a2, shift, fy, fx):
    Dy, Dx = shift
    ly, lx = int(round(Dy / 2)), int(round(Dx / 2))
    ry = (Dy + fy - 2 * ly) / 2
    rx = (Dx + fx - 2 * lx) / 2
    sw2 = (WC * WC).sum()
    out = {}
    for ch, (oy, ox) in (('R', (0, 0)), ('B', (1, 1))):
        c1 = a1[oy::2, ox::2].astype(np.float32) - BLACK
        c2 = np.pad(a2[oy::2, ox::2].astype(np.float32) - BLACK, PAD, mode='reflect')
        _, _, Fa = spectra(tiles(c1, TL, NY, NX), WC)
        _, _, Fb = spectra(tiles(c2[PAD + ly:PAD + ly + NY * TL, PAD + lx:PAD + lx + NX * TL], TL, NY, NX), WC)
        ramp = np.exp(-2j * np.pi * (FYC[None] * ry[:, None, None] + FXC[None] * rx[:, None, None]))
        out['C' + ch] = ((Fa * np.conj(Fb) * ramp).real.reshape(Fa.shape[0], -1) @ MC) / sw2
    return out


def pairs(only=None):
    m = manifest()
    OUT.mkdir(parents=True, exist_ok=True)
    rows = {}
    for r in m['raws']:
        rows[(r['f_set'], r['position_commanded'], r['round'])] = r
    pos = m['positions']
    fs = sorted({k[0] for k in rows})
    if only:
        fs = [f for f in fs if f in only]
    for f in fs:
        for i, p in enumerate(pos):
            out = OUT / ('f%d-p%02d.npz' % (f, i))
            if out.exists():
                continue
            t0 = time.time()
            r1, r2 = rows[(f, p, 1)], rows[(f, p, 2)]
            a1 = decode(r1['file'])
            s1, g1, F1 = frame_stats(a1)
            a2 = decode(r2['file'])
            s2, g2, F2 = frame_stats(a2)
            del F2
            shift = global_shift(g1, g2)
            cr, meta = cross_pair(g1, g2, F1, shift)
            del F1, g1, g2
            cc = cross_colour(a1, a2, shift, cr['fy'], cr['fx'])
            del a1, a2
            save = {k + '_1': v for k, v in s1.items()}
            save.update({k + '_2': v for k, v in s2.items()})
            save.update(cr)
            save.update(cc)
            np.savez(out, **{k: np.asarray(v, np.float32) if np.asarray(v).dtype != bool else v
                             for k, v in save.items()})
            meta.update(f=f, i=i, position=p, files=[r1['file'], r2['file']], seconds=round(time.time() - t0, 1))
            (OUT / ('f%d-p%02d.json' % (f, i))).write_text(json.dumps(meta))
            print('f%d p%02d %d shift %s field sd %.3f %.3f used %s  %.1fs' % (
                f, i, p, meta['shift'], meta['resid_sd'][0], meta['resid_sd'][1], meta['used'], meta['seconds']),
                flush=True)


def units():
    """Band powers of unit-variance white noise on every site, through the same fill and tiles: N_b per unit
    variance (green, red, blue). Also the cross-spectrum of two independent noise frames (must read 0)."""
    rng = np.random.default_rng(1)
    res = {}
    acc = []
    for seed in range(2):
        n1 = rng.standard_normal((H, W)).astype(np.float32) + BLACK
        n2 = rng.standard_normal((H, W)).astype(np.float32) + BLACK
        s1, g1, F1 = frame_stats(n1)
        s2, g2, _ = frame_stats(n2)
        cr, meta = cross_pair(g1, g2, F1, (0, 0))
        acc.append((s1, cr))
    for ch in ('G', 'R', 'B'):
        P = np.concatenate([a[0]['P' + ch] for a in acc])
        res['U' + ch] = P.mean(0).tolist()
        res['U' + ch + '_sem'] = (P.std(0) / np.sqrt(len(P))).tolist()
    C = np.concatenate([a[1]['CG'] for a in acc])
    res['noise_cross_G_mean_over_U'] = (C.mean(0) / np.array(res['UG'])).tolist()
    res['noise_cross_G_sem_over_U'] = (C.std(0) / np.sqrt(len(C)) / np.array(res['UG'])).tolist()
    res['bins_G'] = MG.sum(0).tolist()
    res['bins_C'] = MC.sum(0).tolist()
    res['G_edges'] = G_EDGES
    res['C_edges'] = C_EDGES
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'units.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps(res, indent=1))


def frames32():
    """The tile-size check: green only, 32 px Hann tiles (198 x 297), every frame of both rounds; no cross.
    Bands as for 64 px. Saved per frame in scratch `scan32/`."""
    t32 = 32
    w = hann(t32)
    M, _, _ = band_matrix(t32, G_EDGES, 1)
    out = SCR / 'scan32'
    out.mkdir(parents=True, exist_ok=True)
    for row in manifest()['raws']:
        name = out / ('f%d-r%d-p%d.npz' % (row['f_set'], row['round'], row['position_commanded']))
        if name.exists():
            continue
        a = decode(row['file'])
        g = green_fill(a)
        m, m2, F = spectra(tiles(g, t32, H // t32, W // t32), w)
        P = bandpow(F, M, w)
        mx = tiles(a, t32, H // t32, W // t32).max((1, 2))
        np.savez(name, m=m.astype(np.float32), m2=m2.astype(np.float32), P=P.astype(np.float32),
                 max=mx.astype(np.float32))
        print(name.name, flush=True)


def units32():
    rng = np.random.default_rng(2)
    t32 = 32
    w = hann(t32)
    M, _, _ = band_matrix(t32, G_EDGES, 1)
    acc = []
    for _ in range(2):
        n1 = rng.standard_normal((H, W)).astype(np.float32) + BLACK
        g = green_fill(n1)
        _, _, F = spectra(tiles(g, t32, H // t32, W // t32), w)
        acc.append(bandpow(F, M, w))
    P = np.concatenate(acc)
    res = json.loads((HERE / 'results' / 'units.json').read_text())
    res['UG32'] = P.mean(0).tolist()
    res['bins_G32'] = M.sum(0).tolist()
    (HERE / 'results' / 'units.json').write_text(json.dumps(res, indent=1) + '\n')
    print(res['UG32'], res['bins_G32'])


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'frames32':
        frames32()
        sys.exit(0)
    if cmd == 'units32':
        units32()
        sys.exit(0)
    if cmd == 'units':
        units()
    elif cmd == 'pairs':
        pairs([int(v) for v in sys.argv[2:]] or None)
    elif cmd == 'check':
        print(len(list(OUT.glob('*.npz'))), 'pairs cached')
